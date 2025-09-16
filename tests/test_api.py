"""API endpoint tests."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
import json

from src.main import app
from src.models import Document, DocumentMetadata, ProcessingStatus, DocumentType


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_document():
    """Create sample document for testing."""
    return Document(
        metadata=DocumentMetadata(
            filename="test.pdf",
            file_size=1000,
            processing_status=ProcessingStatus.COMPLETED,
            document_type=DocumentType.CAPITAL_CALL_NOTICE,
            classification_confidence=0.95
        ),
        content="This is a test capital call notice for fund ABC123"
    )


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_success(self, client):
        """Test successful health check."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_collection_stats.return_value = {"total_documents": 10}
            
            response = client.get("/api/v1/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] in ["healthy", "degraded"]
            assert "services" in data
    
    def test_health_check_weaviate_failure(self, client):
        """Test health check when Weaviate is down."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_collection_stats.side_effect = Exception("Connection failed")
            
            response = client.get("/api/v1/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "degraded"
            assert data["services"]["weaviate"] == "unhealthy"


class TestUploadEndpoint:
    """Test document upload endpoint."""
    
    def test_upload_valid_pdf(self, client):
        """Test uploading a valid PDF file."""
        with patch('src.api.routes.document_processor') as mock_processor:
            mock_processor.validate_file.return_value = {"valid": True, "errors": []}
            mock_processor.process_document.return_value = sample_document()
            
            files = {"file": ("test.pdf", b"PDF content", "application/pdf")}
            response = client.post("/api/v1/documents/upload", files=files)
            
            assert response.status_code == 200
            data = response.json()
            assert "document_id" in data
            assert data["status"] == "processing"
    
    def test_upload_invalid_file(self, client):
        """Test uploading an invalid file."""
        with patch('src.api.routes.document_processor') as mock_processor:
            mock_processor.validate_file.return_value = {
                "valid": False, 
                "errors": ["File size exceeds maximum limit"]
            }
            
            files = {"file": ("large.pdf", b"x" * (100 * 1024 * 1024), "application/pdf")}
            response = client.post("/api/v1/documents/upload", files=files)
            
            assert response.status_code == 400
            data = response.json()
            assert "File validation failed" in data["detail"]
    
    def test_upload_processing_failure(self, client):
        """Test upload when document processing fails."""
        with patch('src.api.routes.document_processor') as mock_processor:
            mock_processor.validate_file.return_value = {"valid": True, "errors": []}
            mock_processor.process_document.return_value = None
            
            files = {"file": ("test.pdf", b"PDF content", "application/pdf")}
            response = client.post("/api/v1/documents/upload", files=files)
            
            assert response.status_code == 500
            data = response.json()
            assert "Failed to process document" in data["detail"]


class TestSearchEndpoint:
    """Test document search endpoint."""
    
    def test_search_success(self, client):
        """Test successful document search."""
        with patch('src.api.routes.rag_service') as mock_rag:
            mock_rag.query_documents.return_value = [
                Mock(
                    document=sample_document(),
                    similarity_score=0.95,
                    matched_fields=["content", "fund_id"]
                )
            ]
            
            search_data = {
                "query_text": "capital call fund ABC123",
                "limit": 10,
                "similarity_threshold": 0.7
            }
            response = client.post("/api/v1/documents/search", json=search_data)
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["similarity_score"] == 0.95
    
    def test_search_empty_query(self, client):
        """Test search with empty query."""
        search_data = {"query_text": "", "limit": 10}
        response = client.post("/api/v1/documents/search", json=search_data)
        
        # Should return empty results, not error
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0
    
    def test_search_rag_failure(self, client):
        """Test search when RAG service fails."""
        with patch('src.api.routes.rag_service') as mock_rag:
            mock_rag.query_documents.side_effect = Exception("RAG service error")
            
            search_data = {"query_text": "test query", "limit": 10}
            response = client.post("/api/v1/documents/search", json=search_data)
            
            assert response.status_code == 500
            data = response.json()
            assert "Search failed" in data["detail"]


class TestInsightsEndpoint:
    """Test insights generation endpoint."""
    
    def test_insights_success(self, client):
        """Test successful insights generation."""
        with patch('src.api.routes.rag_service') as mock_rag:
            mock_rag.query_documents.return_value = [Mock()]
            mock_rag.generate_insights.return_value = "Generated insights"
            
            insights_data = {
                "query_text": "fund performance analysis",
                "limit": 10,
                "similarity_threshold": 0.7
            }
            response = client.post("/api/v1/documents/insights", json=insights_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "insights" in data
            assert data["insights"] == "Generated insights"
    
    def test_insights_empty_query(self, client):
        """Test insights with empty query."""
        insights_data = {"query_text": "", "limit": 10}
        response = client.post("/api/v1/documents/insights", json=insights_data)
        
        # Should return empty results, not error
        assert response.status_code == 200
        data = response.json()
        assert data["document_count"] == 0


class TestAnalyticsEndpoint:
    """Test analytics endpoint."""
    
    def test_analytics_success(self, client):
        """Test successful analytics retrieval."""
        with patch('src.api.routes.rag_service') as mock_rag:
            mock_rag.get_collection_analytics.return_value = {
                "total_documents": 100,
                "document_types": {"capital_call_notice": 50, "distribution_notice": 30},
                "collection_health": "healthy"
            }
            
            response = client.get("/api/v1/analytics")
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_documents"] == 100
            assert "document_types" in data
    
    def test_analytics_service_failure(self, client):
        """Test analytics when service fails."""
        with patch('src.api.routes.rag_service') as mock_rag:
            mock_rag.get_collection_analytics.side_effect = Exception("Service error")
            
            response = client.get("/api/v1/analytics")
            
            assert response.status_code == 500
            data = response.json()
            assert "Analytics retrieval failed" in data["detail"]


class TestDocumentStatusEndpoint:
    """Test document status endpoint."""
    
    def test_document_status_found(self, client):
        """Test getting status for existing document."""
        # Mock the processing status
        with patch('src.api.routes.processing_status') as mock_status:
            mock_status.__contains__.return_value = True
            mock_status.__getitem__.return_value = {
                "status": "completed",
                "progress": 100,
                "current_step": "Processing completed",
                "errors": []
            }
            
            response = client.get("/api/v1/documents/test-doc-id/status")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "completed"
            assert data["progress_percentage"] == 100
    
    def test_document_status_not_found(self, client):
        """Test getting status for non-existing document."""
        with patch('src.api.routes.processing_status') as mock_status:
            mock_status.__contains__.return_value = False
            
            response = client.get("/api/v1/documents/non-existent-id/status")
            
            assert response.status_code == 404
            data = response.json()
            assert "Document not found" in data["detail"]


class TestDocumentSummaryEndpoint:
    """Test document summary endpoint."""
    
    def test_document_summary_success(self, client):
        """Test successful document summary generation."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_document_by_id.return_value = sample_document()
            
            with patch('src.api.routes.rag_service') as mock_rag:
                mock_rag.get_document_summary.return_value = "Document summary"
                
                response = client.get("/api/v1/documents/test-doc-id/summary")
                
                assert response.status_code == 200
                data = response.json()
                assert "summary" in data
                assert data["summary"] == "Document summary"
    
    def test_document_summary_not_found(self, client):
        """Test summary for non-existing document."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_document_by_id.return_value = None
            
            response = client.get("/api/v1/documents/non-existent-id/summary")
            
            assert response.status_code == 404
            data = response.json()
            assert "Document not found" in data["detail"]


class TestDeleteEndpoint:
    """Test document deletion endpoint."""
    
    def test_delete_success(self, client):
        """Test successful document deletion."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_document_by_id.return_value = sample_document()
            mock_weaviate.delete_document.return_value = True
            
            with patch('src.api.routes.processing_status') as mock_status:
                mock_status.__contains__.return_value = True
                
                response = client.delete("/api/v1/documents/test-doc-id")
                
                assert response.status_code == 200
                data = response.json()
                assert "deleted successfully" in data["message"]
    
    def test_delete_document_not_found(self, client):
        """Test deletion of non-existing document."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_document_by_id.return_value = None
            
            response = client.delete("/api/v1/documents/non-existent-id")
            
            assert response.status_code == 404
            data = response.json()
            assert "Document not found" in data["detail"]
    
    def test_delete_weaviate_failure(self, client):
        """Test deletion when Weaviate operation fails."""
        with patch('src.api.routes.weaviate_service') as mock_weaviate:
            mock_weaviate.get_document_by_id.return_value = sample_document()
            mock_weaviate.delete_document.return_value = False
            
            response = client.delete("/api/v1/documents/test-doc-id")
            
            assert response.status_code == 500
            data = response.json()
            assert "Failed to delete document" in data["detail"]
