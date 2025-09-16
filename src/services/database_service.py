"""Database service for PostgreSQL operations."""

import logging
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
import asyncpg
from asyncpg import Pool, Connection

from ..config import settings
from ..models import Document, DocumentMetadata, ProcessingStatus

logger = logging.getLogger(__name__)


class DatabaseService:
    """Service for PostgreSQL database operations."""
    
    def __init__(self):
        """Initialize database service."""
        self.pool: Optional[Pool] = None
        self._connection_string = settings.database_url
    
    async def connect(self):
        """Establish database connection pool."""
        try:
            self.pool = await asyncpg.create_pool(
                self._connection_string,
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            logger.info("Connected to PostgreSQL database")
            
            # Create tables if they don't exist
            await self._create_tables()
            
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    async def disconnect(self):
        """Close database connection pool."""
        if self.pool:
            await self.pool.close()
            logger.info("Disconnected from PostgreSQL database")
    
    async def _create_tables(self):
        """Create database tables if they don't exist."""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id UUID PRIMARY KEY,
                    filename VARCHAR(255) NOT NULL,
                    file_size INTEGER NOT NULL,
                    upload_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    processing_status VARCHAR(50) DEFAULT 'pending',
                    document_type VARCHAR(50),
                    classification_confidence FLOAT,
                    processing_errors TEXT[],
                    vector_id VARCHAR(255),
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS extracted_data (
                    id SERIAL PRIMARY KEY,
                    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
                    data_type VARCHAR(50) NOT NULL,
                    field_name VARCHAR(100) NOT NULL,
                    field_value TEXT,
                    confidence_score FLOAT,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS processing_logs (
                    id SERIAL PRIMARY KEY,
                    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
                    step VARCHAR(100) NOT NULL,
                    status VARCHAR(50) NOT NULL,
                    message TEXT,
                    duration_ms INTEGER,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            
            # Create indexes
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_documents_status 
                ON documents(processing_status)
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_documents_type 
                ON documents(document_type)
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_extracted_data_document_id 
                ON extracted_data(document_id)
            """)
            
            logger.info("Database tables created/verified")
    
    async def save_document_metadata(self, document: Document) -> bool:
        """Save document metadata to database."""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO documents (
                        id, filename, file_size, upload_timestamp,
                        processing_status, document_type, classification_confidence,
                        processing_errors, vector_id
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    ON CONFLICT (id) DO UPDATE SET
                        processing_status = EXCLUDED.processing_status,
                        document_type = EXCLUDED.document_type,
                        classification_confidence = EXCLUDED.classification_confidence,
                        processing_errors = EXCLUDED.processing_errors,
                        vector_id = EXCLUDED.vector_id,
                        updated_at = NOW()
                """, 
                document.metadata.document_id,
                document.metadata.filename,
                document.metadata.file_size,
                document.metadata.upload_timestamp,
                document.metadata.processing_status.value,
                document.metadata.document_type.value if document.metadata.document_type else None,
                document.metadata.classification_confidence,
                document.metadata.processing_errors,
                document.vector_id
                )
                
                logger.info(f"Saved document metadata for {document.metadata.document_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to save document metadata: {e}")
            return False
    
    async def save_extracted_data(self, document_id: str, extracted_data: Dict[str, Any]) -> bool:
        """Save extracted data to database."""
        try:
            async with self.pool.acquire() as conn:
                # Clear existing extracted data for this document
                await conn.execute(
                    "DELETE FROM extracted_data WHERE document_id = $1",
                    document_id
                )
                
                # Insert new extracted data
                for data_type, fields in extracted_data.items():
                    if fields and isinstance(fields, dict):
                        for field_name, field_data in fields.items():
                            if isinstance(field_data, dict) and 'value' in field_data:
                                await conn.execute("""
                                    INSERT INTO extracted_data (
                                        document_id, data_type, field_name,
                                        field_value, confidence_score
                                    ) VALUES ($1, $2, $3, $4, $5)
                                """,
                                document_id,
                                data_type,
                                field_name,
                                str(field_data['value']),
                                field_data.get('confidence', 0.0)
                                )
                
                logger.info(f"Saved extracted data for document {document_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to save extracted data: {e}")
            return False
    
    async def log_processing_step(self, document_id: str, step: str, status: str, 
                                message: str = None, duration_ms: int = None) -> bool:
        """Log a processing step."""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO processing_logs (
                        document_id, step, status, message, duration_ms
                    ) VALUES ($1, $2, $3, $4, $5)
                """,
                document_id, step, status, message, duration_ms
                )
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to log processing step: {e}")
            return False
    
    async def get_document_by_id(self, document_id: str) -> Optional[Document]:
        """Get document by ID."""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT * FROM documents WHERE id = $1
                """, document_id)
                
                if not row:
                    return None
                
                # Convert row to Document object
                metadata = DocumentMetadata(
                    document_id=row['id'],
                    filename=row['filename'],
                    file_size=row['file_size'],
                    upload_timestamp=row['upload_timestamp'],
                    processing_status=ProcessingStatus(row['processing_status']),
                    document_type=row['document_type'],
                    classification_confidence=row['classification_confidence'],
                    processing_errors=row['processing_errors'] or []
                )
                
                return Document(
                    metadata=metadata,
                    content="",  # Content is stored in Weaviate
                    vector_id=row['vector_id']
                )
                
        except Exception as e:
            logger.error(f"Failed to get document by ID: {e}")
            return None
    
    async def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        try:
            async with self.pool.acquire() as conn:
                # Get document counts by status
                status_counts = await conn.fetch("""
                    SELECT processing_status, COUNT(*) as count
                    FROM documents
                    GROUP BY processing_status
                """)
                
                # Get document counts by type
                type_counts = await conn.fetch("""
                    SELECT document_type, COUNT(*) as count
                    FROM documents
                    WHERE document_type IS NOT NULL
                    GROUP BY document_type
                """)
                
                # Get processing time stats
                time_stats = await conn.fetchrow("""
                    SELECT 
                        AVG(duration_ms) as avg_duration,
                        MIN(duration_ms) as min_duration,
                        MAX(duration_ms) as max_duration
                    FROM processing_logs
                    WHERE duration_ms IS NOT NULL
                """)
                
                return {
                    "status_counts": {row['processing_status']: row['count'] for row in status_counts},
                    "type_counts": {row['document_type']: row['count'] for row in type_counts},
                    "processing_times": {
                        "avg_ms": float(time_stats['avg_duration']) if time_stats['avg_duration'] else 0,
                        "min_ms": int(time_stats['min_duration']) if time_stats['min_duration'] else 0,
                        "max_ms": int(time_stats['max_duration']) if time_stats['max_duration'] else 0
                    }
                }
                
        except Exception as e:
            logger.error(f"Failed to get processing stats: {e}")
            return {}
    
    async def health_check(self) -> bool:
        """Check database health."""
        try:
            async with self.pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False


# Global database service instance
database_service = DatabaseService()
