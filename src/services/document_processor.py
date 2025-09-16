"""Document processing service for PDF ingestion and text extraction."""

import logging
import PyPDF2
import io
from typing import Optional, Dict, Any
from pathlib import Path

from ..models import Document, DocumentMetadata, ProcessingStatus

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Service for processing and extracting text from documents."""
    
    def __init__(self):
        """Initialize document processor."""
        self.supported_extensions = {'.pdf', '.txt', '.docx'}
    
    async def process_pdf(self, file_content: bytes, filename: str) -> Optional[str]:
        """Extract text from PDF content."""
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
            text_content = ""
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text_content += page.extract_text() + "\n"
            
            logger.info(f"Extracted {len(text_content)} characters from PDF: {filename}")
            return text_content.strip()
            
        except Exception as e:
            logger.error(f"Failed to process PDF {filename}: {e}")
            return None
    
    async def process_txt(self, file_content: bytes, filename: str) -> Optional[str]:
        """Extract text from TXT content."""
        try:
            text_content = file_content.decode('utf-8')
            logger.info(f"Extracted {len(text_content)} characters from TXT: {filename}")
            return text_content.strip()
            
        except Exception as e:
            logger.error(f"Failed to process TXT {filename}: {e}")
            return None
    
    async def process_document(self, file_content: bytes, filename: str) -> Optional[Document]:
        """Process a document and extract text content."""
        try:
            file_path = Path(filename)
            file_extension = file_path.suffix.lower()
            
            if file_extension not in self.supported_extensions:
                logger.warning(f"Unsupported file type: {file_extension}")
                return None
            
            # Extract text based on file type
            text_content = None
            if file_extension == '.pdf':
                text_content = await self.process_pdf(file_content, filename)
            elif file_extension == '.txt':
                text_content = await self.process_txt(file_content, filename)
            elif file_extension == '.docx':
                # TODO: Implement DOCX processing
                logger.warning("DOCX processing not yet implemented")
                return None
            
            if not text_content:
                logger.error(f"Failed to extract text from {filename}")
                return None
            
            # Create document metadata
            metadata = DocumentMetadata(
                filename=filename,
                file_size=len(file_content),
                processing_status=ProcessingStatus.COMPLETED
            )
            
            # Create document
            document = Document(
                metadata=metadata,
                content=text_content
            )
            
            logger.info(f"Successfully processed document: {filename}")
            return document
            
        except Exception as e:
            logger.error(f"Failed to process document {filename}: {e}")
            return None
    
    def validate_file(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Validate uploaded file."""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check file size
        max_size = 50 * 1024 * 1024  # 50MB
        if len(file_content) > max_size:
            validation_result["valid"] = False
            validation_result["errors"].append(f"File size exceeds maximum limit of {max_size // (1024*1024)}MB")
        
        # Check file extension
        file_path = Path(filename)
        file_extension = file_path.suffix.lower()
        
        if file_extension not in self.supported_extensions:
            validation_result["valid"] = False
            validation_result["errors"].append(f"Unsupported file type: {file_extension}")
        
        # Check if file is empty
        if len(file_content) == 0:
            validation_result["valid"] = False
            validation_result["errors"].append("File is empty")
        
        return validation_result


# Global processor instance
document_processor = DocumentProcessor()
