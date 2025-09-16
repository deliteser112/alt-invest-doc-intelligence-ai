"""Weaviate vector database service for document storage and retrieval."""

import logging
import os
from typing import List, Dict, Any, Optional, Tuple
try:
    import weaviate
    from weaviate.classes.config import Property, DataType
    WEAVIATE_AVAILABLE = True
except ImportError:
    WEAVIATE_AVAILABLE = False
    weaviate = None
    Property = None
    DataType = None
import openai

logger = logging.getLogger(__name__)


class WeaviateService:
    """Service for Weaviate vector database operations."""
    
    def __init__(self, url: str = None, api_key: str = None):
        """Initialize Weaviate service."""
        self.url = url or os.getenv("WEAVIATE_URL", "http://localhost:8080")
        self.api_key = api_key or os.getenv("WEAVIATE_API_KEY")
        self.client = None
        
        # Check if Weaviate is available
        if not WEAVIATE_AVAILABLE:
            logger.warning("Weaviate module not available, service will be disabled")
            return
        
        # Initialize Weaviate client
        try:
            if self.api_key:
                self.client = weaviate.connect_to_weaviate_cloud(
                    cluster_url=self.url,
                    api_key=self.api_key
                )
            else:
                self.client = weaviate.connect_to_local(
                    host="localhost",
                    port=8080
                )
            
            self.collection_name = "AlternativeInvestmentDocuments"
            self._setup_collection()
            logger.info("Weaviate service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Weaviate service: {e}")
            self.client = None

    def _setup_collection(self):
        """Set up the document collection in Weaviate."""
        if not self.client:
            return
            
        try:
            # Check if collection exists
            if self.client.collections.exists(self.collection_name):
                logger.info(f"Collection {self.collection_name} already exists")
                return
            
            # Create collection with schema
            self.client.collections.create(
                name=self.collection_name,
                properties=[
                    Property(name="document_id", data_type=DataType.TEXT),
                    Property(name="filename", data_type=DataType.TEXT),
                    Property(name="document_type", data_type=DataType.TEXT),
                    Property(name="content", data_type=DataType.TEXT),
                    Property(name="file_size", data_type=DataType.INT),
                    Property(name="word_count", data_type=DataType.INT),
                    Property(name="upload_timestamp", data_type=DataType.DATE),
                    Property(name="fund_id", data_type=DataType.TEXT),
                    Property(name="call_amount", data_type=DataType.NUMBER),
                    Property(name="distribution_amount", data_type=DataType.NUMBER),
                    Property(name="valuation_amount", data_type=DataType.NUMBER),
                    Property(name="currency", data_type=DataType.TEXT),
                    Property(name="extracted_data", data_type=DataType.TEXT),  # JSON string
                ],
                vectorizer_config=weaviate.classes.config.Configure.Vectorizer.text2vec_openai(
                    model="text-embedding-3-large",
                    dimensions=3072
                )
            )
            logger.info(f"Collection {self.collection_name} created successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup collection: {e}")

    async def add_document(self, document_data: Dict[str, Any]) -> Optional[str]:
        """
        Add a document to Weaviate.
        
        Args:
            document_data: Document data including content and metadata
            
        Returns:
            Document ID if successful, None otherwise
        """
        if not self.client:
            logger.error("Weaviate client not initialized")
            return None
            
        try:
            collection = self.client.collections.get(self.collection_name)
            
            # Prepare data for insertion
            properties = {
                "document_id": document_data.get("document_id", ""),
                "filename": document_data.get("filename", ""),
                "document_type": document_data.get("document_type", "unknown"),
                "content": document_data.get("content", ""),
                "file_size": document_data.get("file_size", 0),
                "word_count": document_data.get("word_count", 0),
                "upload_timestamp": document_data.get("upload_timestamp", ""),
                "fund_id": document_data.get("fund_id", ""),
                "call_amount": document_data.get("call_amount"),
                "distribution_amount": document_data.get("distribution_amount"),
                "valuation_amount": document_data.get("valuation_amount"),
                "currency": document_data.get("currency", ""),
                "extracted_data": document_data.get("extracted_data", "{}")
            }
            
            # Insert document
            result = collection.data.insert(
                properties=properties
            )
            
            document_id = str(result)
            logger.info(f"Document added to Weaviate with ID: {document_id}")
            return document_id
            
        except Exception as e:
            logger.error(f"Failed to add document to Weaviate: {e}")
            return None

    async def search_documents(self, query: str, limit: int = 10, 
                             similarity_threshold: float = 0.7,
                             document_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search documents using vector similarity.
        
        Args:
            query: Search query text
            limit: Maximum number of results
            similarity_threshold: Minimum similarity score
            document_types: Filter by document types
            
        Returns:
            List of search results with similarity scores
        """
        if not self.client:
            logger.error("Weaviate client not initialized")
            return []
            
        try:
            collection = self.client.collections.get(self.collection_name)
            
            # Build where clause for filtering
            where_clause = None
            if document_types:
                where_clause = {
                    "path": ["document_type"],
                    "operator": "ContainsAny",
                    "valueText": document_types
                }
            
            # Perform vector search
            response = collection.query.near_text(
                query=query,
                limit=limit,
                where=where_clause,
                return_metadata=weaviate.classes.query.MetadataQuery(distance=True)
            )
            
            results = []
            for obj in response.objects:
                # Calculate similarity score (1 - distance)
                distance = obj.metadata.distance
                similarity_score = max(0, 1 - distance) if distance is not None else 0
                
                if similarity_score >= similarity_threshold:
                    results.append({
                        "document_id": obj.properties.get("document_id"),
                        "filename": obj.properties.get("filename"),
                        "document_type": obj.properties.get("document_type"),
                        "content": obj.properties.get("content"),
                        "similarity_score": similarity_score,
                        "metadata": obj.properties
                    })
            
            # Sort by similarity score
            results.sort(key=lambda x: x["similarity_score"], reverse=True)
            
            logger.info(f"Found {len(results)} documents matching query")
            return results
            
        except Exception as e:
            logger.error(f"Failed to search documents: {e}")
            return []

    async def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific document by ID.
        
        Args:
            document_id: Document ID to retrieve
            
        Returns:
            Document data if found, None otherwise
        """
        if not self.client:
            logger.error("Weaviate client not initialized")
            return None
            
        try:
            collection = self.client.collections.get(self.collection_name)
            
            response = collection.query.get(
                where={
                    "path": ["document_id"],
                    "operator": "Equal",
                    "valueText": document_id
                },
                limit=1
            )
            
            if response.objects:
                obj = response.objects[0]
                return {
                    "document_id": obj.properties.get("document_id"),
                    "filename": obj.properties.get("filename"),
                    "document_type": obj.properties.get("document_type"),
                    "content": obj.properties.get("content"),
                    "metadata": obj.properties
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get document: {e}")
            return None

    async def delete_document(self, document_id: str) -> bool:
        """
        Delete a document by ID.
        
        Args:
            document_id: Document ID to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            logger.error("Weaviate client not initialized")
            return False
            
        try:
            collection = self.client.collections.get(self.collection_name)
            
            # Find document UUID first
            response = collection.query.get(
                where={
                    "path": ["document_id"],
                    "operator": "Equal",
                    "valueText": document_id
                },
                limit=1
            )
            
            if response.objects:
                obj_uuid = response.objects[0].uuid
                collection.data.delete_by_id(obj_uuid)
                logger.info(f"Document {document_id} deleted successfully")
                return True
            
            logger.warning(f"Document {document_id} not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            return False

    async def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get collection statistics.
        
        Returns:
            Dictionary with collection statistics
        """
        if not self.client:
            return {"error": "Weaviate client not initialized"}
            
        try:
            collection = self.client.collections.get(self.collection_name)
            
            # Get total count
            response = collection.aggregate.over_all(total_count=True)
            total_count = response.total_count
            
            # Get document type distribution
            type_response = collection.aggregate.group_by(
                properties=["document_type"],
                total_count=True
            )
            
            document_types = {}
            for group in type_response.groups:
                doc_type = group.properties["document_type"]
                count = group.total_count
                document_types[doc_type] = count
            
            return {
                "total_documents": total_count,
                "document_types": document_types,
                "collection_health": "healthy" if total_count > 0 else "empty"
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"error": str(e)}

    def close(self):
        """Close Weaviate connection."""
        if self.client:
            self.client.close()
            logger.info("Weaviate connection closed")


# Global instance
weaviate_service = WeaviateService()