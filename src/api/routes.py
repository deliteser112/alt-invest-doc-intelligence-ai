"""FastAPI routes for the Alternative Investments Document Intelligence platform."""

import logging
from typing import List, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
import uuid

from ..models import (
    DocumentQuery, DocumentSearchResult, DocumentUploadResponse,
    DocumentProcessingStatus, HealthCheck, DocumentType
)
from ..services.weaviate_service import weaviate_service
from ..services.document_processor import document_processor
from ..services.document_classifier import document_classifier
from ..services.field_extractor import field_extractor
from ..services.rag_service import RAGService

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Initialize RAG service
rag_service = RAGService(weaviate_service, field_extractor)

# In-memory storage for processing status (in production, use Redis or database)
processing_status = {}


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint."""
    try:
        # Check Weaviate connection
        weaviate_health = "healthy"
        try:
            await weaviate_service.get_collection_stats()
        except Exception:
            weaviate_health = "unhealthy"
        
        return HealthCheck(
            status="healthy" if weaviate_health == "healthy" else "degraded",
            services={
                "weaviate": weaviate_health,
                "api": "healthy"
            }
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")


@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload and process a document."""
    try:
        # Validate file
        file_content = await file.read()
        validation = document_processor.validate_file(file_content, file.filename)
        
        if not validation["valid"]:
            raise HTTPException(
                status_code=400,
                detail=f"File validation failed: {', '.join(validation['errors'])}"
            )
        
        # Process document
        document = await document_processor.process_document(file_content, file.filename)
        if not document:
            raise HTTPException(status_code=500, detail="Failed to process document")
        
        # Store processing status
        doc_id = document.metadata.document_id
        processing_status[str(doc_id)] = {
            "status": "processing",
            "progress": 0,
            "current_step": "Document processed, starting classification...",
            "errors": []
        }
        
        # Add background tasks
        background_tasks.add_task(process_document_pipeline, document)
        
        return DocumentUploadResponse(
            document_id=doc_id,
            status="processing",
            message="Document uploaded successfully, processing in background"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail="Upload failed")


async def process_document_pipeline(document):
    """Process document through the complete pipeline."""
    doc_id = str(document.metadata.document_id)
    
    try:
        # Update status
        processing_status[doc_id]["progress"] = 20
        processing_status[doc_id]["current_step"] = "Classifying document type..."
        
        # Classify document
        classification_result = await document_classifier.classify_document(document)
        document.metadata.document_type = classification_result["document_type"]
        document.metadata.classification_confidence = classification_result["confidence"]
        
        # Update status
        processing_status[doc_id]["progress"] = 50
        processing_status[doc_id]["current_step"] = "Extracting structured data..."
        
        # Extract fields
        extracted_data = await field_extractor.extract_fields(document)
        document.extracted_data = extracted_data
        
        # Update status
        processing_status[doc_id]["progress"] = 80
        processing_status[doc_id]["current_step"] = "Storing in vector database..."
        
        # Store in Weaviate
        vector_id = await weaviate_service.add_document(document)
        document.vector_id = vector_id
        
        # Update status
        processing_status[doc_id]["status"] = "completed"
        processing_status[doc_id]["progress"] = 100
        processing_status[doc_id]["current_step"] = "Processing completed"
        
        logger.info(f"Document {doc_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Document processing failed for {doc_id}: {e}")
        processing_status[doc_id]["status"] = "failed"
        processing_status[doc_id]["errors"].append(str(e))
        processing_status[doc_id]["current_step"] = "Processing failed"


@router.get("/documents/{document_id}/status", response_model=DocumentProcessingStatus)
async def get_document_status(document_id: str):
    """Get processing status of a document."""
    if document_id not in processing_status:
        raise HTTPException(status_code=404, detail="Document not found")
    
    status_info = processing_status[document_id]
    return DocumentProcessingStatus(
        document_id=uuid.UUID(document_id),
        status=status_info["status"],
        progress_percentage=status_info["progress"],
        current_step=status_info["current_step"],
        errors=status_info["errors"]
    )


@router.post("/documents/search", response_model=List[DocumentSearchResult])
async def search_documents(query: DocumentQuery):
    """Search documents using RAG."""
    try:
        results = await rag_service.query_documents(query)
        return results
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail="Search failed")


@router.post("/documents/insights")
async def generate_insights(query: DocumentQuery):
    """Generate insights from document search results."""
    try:
        # Search for relevant documents
        search_results = await rag_service.query_documents(query)
        
        # Generate insights
        insights = await rag_service.generate_insights(query, search_results)
        
        return {
            "query": query.query_text,
            "document_count": len(search_results),
            "insights": insights,
            "search_results": search_results
        }
    except Exception as e:
        logger.error(f"Insights generation failed: {e}")
        raise HTTPException(status_code=500, detail="Insights generation failed")


@router.get("/documents/{document_id}/summary")
async def get_document_summary(document_id: str):
    """Get summary of a specific document."""
    try:
        # Get document from Weaviate
        document = await weaviate_service.get_document_by_id(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Generate summary
        summary = await rag_service.get_document_summary(document)
        
        return {
            "document_id": document_id,
            "summary": summary,
            "document_type": document.metadata.document_type,
            "filename": document.metadata.filename
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        raise HTTPException(status_code=500, detail="Summary generation failed")


@router.get("/analytics")
async def get_analytics():
    """Get collection analytics."""
    try:
        analytics = await rag_service.get_collection_analytics()
        return analytics
    except Exception as e:
        logger.error(f"Analytics retrieval failed: {e}")
        raise HTTPException(status_code=500, detail="Analytics retrieval failed")


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document."""
    try:
        # Get document to find vector ID
        document = await weaviate_service.get_document_by_id(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete from Weaviate
        success = await weaviate_service.delete_document(document.vector_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete document")
        
        # Remove from processing status
        if document_id in processing_status:
            del processing_status[document_id]
        
        return {"message": "Document deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Document deletion failed: {e}")
        raise HTTPException(status_code=500, detail="Document deletion failed")
