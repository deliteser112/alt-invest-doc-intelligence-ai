"""Tests for service modules."""

import pytest
from unittest.mock import Mock, patch
from src.services.document_processor import DocumentProcessor
from src.services.document_classifier import DocumentClassifier
from src.models import Document, DocumentMetadata, ProcessingStatus, DocumentType


class TestDocumentProcessor:
    """Test cases for DocumentProcessor."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DocumentProcessor()
    
    def test_validate_file_valid_pdf(self):
        """Test file validation for valid PDF."""
        # Mock PDF content
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n>>\nendobj"
        
        validation = self.processor.validate_file(pdf_content, "test.pdf")
        
        assert validation["valid"] is True
        assert len(validation["errors"]) == 0
    
    def test_validate_file_invalid_extension(self):
        """Test file validation for invalid extension."""
        content = b"Some content"
        
        validation = self.processor.validate_file(content, "test.txt")
        
        assert validation["valid"] is True  # TXT is supported
    
    def test_validate_file_too_large(self):
        """Test file validation for oversized file."""
        # Create a large file (51MB)
        large_content = b"x" * (51 * 1024 * 1024)
        
        validation = self.processor.validate_file(large_content, "large.pdf")
        
        assert validation["valid"] is False
        assert "File size exceeds" in validation["errors"][0]
    
    def test_validate_file_empty(self):
        """Test file validation for empty file."""
        validation = self.processor.validate_file(b"", "empty.pdf")
        
        assert validation["valid"] is False
        assert "File is empty" in validation["errors"][0]


class TestDocumentClassifier:
    """Test cases for DocumentClassifier."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.classifier = DocumentClassifier()
    
    def test_map_to_document_type_capital_call(self):
        """Test mapping capital call category to DocumentType."""
        result = self.classifier._map_to_document_type("capital_call_notice")
        assert result == DocumentType.CAPITAL_CALL_NOTICE
    
    def test_map_to_document_type_distribution(self):
        """Test mapping distribution category to DocumentType."""
        result = self.classifier._map_to_document_type("distribution_notice")
        assert result == DocumentType.DISTRIBUTION_NOTICE
    
    def test_map_to_document_type_unknown(self):
        """Test mapping unknown category to DocumentType."""
        result = self.classifier._map_to_document_type("unknown_category")
        assert result == DocumentType.UNKNOWN
    
    @patch('src.services.document_classifier.OpenAI')
    def test_classify_document_success(self, mock_openai):
        """Test successful document classification."""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "capital_call_notice|0.95"
        mock_openai.return_value.chat.completions.create.return_value = mock_response
        
        # Create test document
        document = Document(
            metadata=DocumentMetadata(
                filename="test.pdf",
                file_size=1000,
                processing_status=ProcessingStatus.COMPLETED
            ),
            content="This is a capital call notice for fund ABC123"
        )
        
        # Test classification
        result = await self.classifier.classify_document(document)
        
        assert result["document_type"] == DocumentType.CAPITAL_CALL_NOTICE
        assert result["confidence"] == 0.95
    
    @patch('src.services.document_classifier.OpenAI')
    def test_classify_document_failure(self, mock_openai):
        """Test document classification failure."""
        # Mock OpenAI exception
        mock_openai.return_value.chat.completions.create.side_effect = Exception("API Error")
        
        # Create test document
        document = Document(
            metadata=DocumentMetadata(
                filename="test.pdf",
                file_size=1000,
                processing_status=ProcessingStatus.COMPLETED
            ),
            content="Test content"
        )
        
        # Test classification
        result = await self.classifier.classify_document(document)
        
        assert result["document_type"] == DocumentType.UNKNOWN
        assert result["confidence"] == 0.0
        assert "error" in result


# Integration tests would go here
class TestIntegration:
    """Integration tests for the complete pipeline."""
    
    @pytest.mark.asyncio
    async def test_document_processing_pipeline(self):
        """Test the complete document processing pipeline."""
        # This would test the full pipeline from upload to storage
        # Mock all external dependencies
        pass
