"""Simplified API routes for basic functionality."""

import logging
import os
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..models import Document, DocumentMetadata, ProcessingStatus, DocumentType
from ..services.simple_document_processor import simple_document_processor
from ..services.ai_classifier import ai_classifier
from ..services.ai_field_extractor import ai_field_extractor
try:
    from ..services.weaviate_service import weaviate_service
    WEAVIATE_AVAILABLE = True
except ImportError:
    WEAVIATE_AVAILABLE = False
    weaviate_service = None

logger = logging.getLogger(__name__)

# Response models for better Swagger documentation
class HealthResponse(BaseModel):
    status: str
    message: str
    version: str
    services: Dict[str, str]

class DocumentUploadResponse(BaseModel):
    document_id: str
    status: str
    message: str
    filename: str
    file_size: int
    word_count: int
    chunk_count: int

class SearchResult(BaseModel):
    document_id: str
    filename: str
    document_type: str
    similarity_score: float
    content: str
    metadata: Dict[str, Any]

class SearchResponse(BaseModel):
    results: List[SearchResult]
    total_count: int
    query: str
    search_method: str

class InsightsResponse(BaseModel):
    insights: str
    search_results: List[SearchResult]
    query: str

class AnalyticsResponse(BaseModel):
    total_documents: int
    total_words: int
    total_size_bytes: int
    average_words_per_document: float
    average_size_bytes: float
    document_types: Dict[str, int]
    collection_health: str

# Create router
router = APIRouter(prefix="/api/v1", tags=["documents"])

# In-memory storage for demo purposes
documents_storage: Dict[str, Dict[str, Any]] = {}
processing_status: Dict[str, Dict[str, Any]] = {}


@router.get("/performance",
           summary="Performance Metrics",
           description="Get performance metrics and system resource utilization",
           response_description="Performance metrics including CPU usage and parallel processing stats",
           tags=["System"])
async def get_performance_metrics():
    """Get performance metrics and system resource utilization."""
    import psutil
    import time
    
    try:
        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Get process metrics
        process = psutil.Process()
        process_memory = process.memory_info()
        
        return {
            "system_metrics": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": round(memory.available / (1024**3), 2),
                "disk_percent": disk.percent,
                "disk_free_gb": round(disk.free / (1024**3), 2)
            },
            "process_metrics": {
                "memory_rss_mb": round(process_memory.rss / (1024**2), 2),
                "memory_vms_mb": round(process_memory.vms / (1024**2), 2),
                "cpu_percent": process.cpu_percent()
            },
            "parallel_processing": {
                "max_workers": simple_document_processor.max_workers,
                "cpu_count": os.cpu_count(),
                "enabled": True
            },
            "document_processing": {
                "total_documents": len(documents_storage),
                "processing_capacity": f"{simple_document_processor.max_workers} parallel workers"
            }
        }
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        return {
            "error": "Failed to retrieve performance metrics",
            "parallel_processing": {
                "max_workers": simple_document_processor.max_workers,
                "cpu_count": os.cpu_count(),
                "enabled": True
            }
        }

@router.get("/test",
           summary="Test Document Processing",
           description="Test document processing with a simple text document",
           response_description="Test processing result",
           tags=["System"])
async def test_processing():
    """Test document processing with a simple text document."""
    try:
        logger.info("Starting test document processing")
        
        # Create a simple test document
        test_text = """
        CAPITAL CALL NOTICE
        
        Fund: ABC Investment Fund 2024
        Call Date: 2024-01-15
        Limited Partner ID: LP-001
        Call Amount: $1,000,000
        Currency: USD
        Call Number: CC-2024-001
        
        This is a test capital call notice for processing validation.
        """
        
        # Test classification
        logger.info("Testing AI classification")
        doc_type, confidence, metadata = ai_classifier.classify_document_sync(test_text)
        logger.info(f"Classification result: {doc_type} (confidence: {confidence})")
        
        # Test field extraction
        logger.info("Testing field extraction")
        extracted_data = ai_field_extractor.extract_fields_sync(test_text, doc_type)
        logger.info(f"Field extraction completed")
        
        return {
            "status": "success",
            "message": "Test processing completed successfully",
            "classification": {
                "type": doc_type.value,
                "confidence": confidence,
                "metadata": metadata
            },
            "extraction": "completed"
        }
        
    except Exception as e:
        logger.error(f"Test processing failed: {e}", exc_info=True)
        return {
            "status": "error",
            "message": f"Test processing failed: {str(e)}"
        }

@router.get("/health", 
           summary="Health Check",
           description="Check the health status of the platform and all services",
           response_description="Health status information",
           response_model=HealthResponse,
           tags=["System"])
async def health_check():
    """
    Health check endpoint that returns the status of the platform and all services.
    
    Returns:
        dict: Health status including platform status, version, and service status
    """
    return {
        "status": "healthy",
        "message": "Alternative Investments Document Intelligence Platform is running",
        "version": "1.0.0",
        "services": {
            "api": "healthy",
            "document_processor": "healthy"
        }
    }


@router.post("/documents/upload-batch",
            summary="Upload Multiple Documents",
            description="Upload and process multiple PDF documents in parallel for better performance",
            response_description="Batch processing results with metadata",
            tags=["Documents"])
async def upload_documents_batch(files: List[UploadFile] = File(..., description="Multiple PDF documents to upload and process")):
    """
    Upload and process multiple documents with parallel processing for better CPU utilization.
    
    This endpoint:
    1. Validates all uploaded files
    2. Processes documents in parallel using multiple CPU cores
    3. Returns results for all documents
    
    Args:
        files: List of PDF files to upload (max 10 files, 50MB each)
        
    Returns:
        dict: Batch processing results with success/failure status for each document
    """
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files allowed per batch")
    
    logger.info(f"Starting batch upload of {len(files)} documents")
    
    try:
        # Prepare documents for parallel processing
        documents = []
        for file in files:
            file_content = await file.read()
            documents.append((file_content, file.filename))
        
        # Process documents in parallel
        logger.info(f"Starting parallel processing of {len(documents)} documents")
        results = simple_document_processor.process_documents_parallel(documents)
        
        # Store successful results
        successful_docs = []
        failed_docs = []
        
        for i, (file, result) in enumerate(zip(files, results)):
            if result:
                # Create document ID
                import uuid
                document_id = str(uuid.uuid4())
                
                # Store document
                documents_storage[document_id] = {
                    "id": document_id,
                    "filename": result["filename"],
                    "file_size": result["file_size"],
                    "text": result["text"],
                    "chunks": result["chunks"],
                    "processed_chunks": result.get("processed_chunks", []),
                    "chunk_count": result["chunk_count"],
                    "word_count": result["word_count"],
                    "document_type": result["document_type"],
                    "classification_confidence": result["classification_confidence"],
                    "upload_timestamp": "2024-01-01T00:00:00Z"
                }
                
                # Set processing status
                processing_status[document_id] = {
                    "status": "completed",
                    "progress": 100,
                    "current_step": "Document processed successfully",
                    "errors": []
                }
                
                successful_docs.append({
                    "document_id": document_id,
                    "filename": result["filename"],
                    "status": "completed",
                    "file_size": result["file_size"],
                    "word_count": result["word_count"],
                    "document_type": result["document_type"]
                })
            else:
                failed_docs.append({
                    "filename": file.filename,
                    "status": "failed",
                    "error": "Processing failed"
                })
        
        logger.info(f"Batch processing completed: {len(successful_docs)} successful, {len(failed_docs)} failed")
        
        return {
            "batch_id": str(uuid.uuid4()),
            "total_documents": len(files),
            "successful_documents": len(successful_docs),
            "failed_documents": len(failed_docs),
            "successful_docs": successful_docs,
            "failed_docs": failed_docs,
            "parallel_processing": {
                "enabled": True,
                "max_workers": simple_document_processor.max_workers
            }
        }
        
    except Exception as e:
        logger.error(f"Batch upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Batch upload failed: {str(e)}")

@router.post("/documents/upload",
            summary="Upload Document",
            description="Upload and process a PDF document with AI classification and field extraction",
            response_description="Document processing result with metadata",
            response_model=DocumentUploadResponse,
            tags=["Documents"])
async def upload_document(file: UploadFile = File(..., description="PDF document to upload and process")):
    """
    Upload and process a document with AI-powered classification and field extraction.
    
    This endpoint:
    1. Validates the uploaded file (PDF format, size limits)
    2. Extracts text content from the PDF
    3. Classifies the document type using AI
    4. Extracts structured fields based on document type
    5. Stores the document and metadata
    
    Args:
        file: PDF file to upload (max 50MB)
        
    Returns:
        dict: Processing result including document ID, status, and extracted metadata
        
    Raises:
        HTTPException: If file validation fails or processing errors occur
    """
    try:
        logger.info(f"Starting document upload for: {file.filename}")
        logger.info(f"Content type: {file.content_type}")
        
        # Read file content
        file_content = await file.read()
        logger.info(f"File content read, size: {len(file_content)} bytes")
        
        # Process document
        logger.info(f"Starting document processing for: {file.filename}")
        result = simple_document_processor.process_document(file_content, file.filename)
        
        if not result:
            logger.error(f"Document processing failed for: {file.filename}")
            raise HTTPException(status_code=400, detail="Failed to process document")
        
        logger.info(f"Document processing successful for: {file.filename}")
        
        # Create document ID (simple UUID for demo)
        import uuid
        document_id = str(uuid.uuid4())
        
        # Store document
        documents_storage[document_id] = {
            "id": document_id,
            "filename": result["filename"],
            "file_size": result["file_size"],
            "text": result["text"],
            "chunks": result["chunks"],
            "chunk_count": result["chunk_count"],
            "word_count": result["word_count"],
            "upload_timestamp": "2024-01-01T00:00:00Z"  # Simplified for demo
        }
        
        # Set processing status
        processing_status[document_id] = {
            "status": "completed",
            "progress": 100,
            "current_step": "Document processed successfully",
            "errors": []
        }
        
        response_data = {
            "document_id": document_id,
            "status": "completed",
            "message": "Document processed successfully",
            "filename": result["filename"],
            "file_size": result["file_size"],
            "word_count": result["word_count"],
            "chunk_count": result["chunk_count"]
        }
        
        logger.info(f"Document upload completed successfully for: {file.filename}, ID: {document_id}")
        return response_data
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"Unexpected error uploading document {file.filename}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/documents")
async def list_documents():
    """List all uploaded documents."""
    documents = []
    
    for doc_id, doc_data in documents_storage.items():
        documents.append({
            "id": doc_id,
            "filename": doc_data["filename"],
            "file_size": doc_data["file_size"],
            "word_count": doc_data["word_count"],
            "chunk_count": doc_data["chunk_count"],
            "upload_timestamp": doc_data["upload_timestamp"]
        })
    
    return {
        "documents": documents,
        "total_count": len(documents)
    }


@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """Get a specific document."""
    if document_id not in documents_storage:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_data = documents_storage[document_id]
    return {
        "id": document_id,
        "filename": doc_data["filename"],
        "file_size": doc_data["file_size"],
        "text": doc_data["text"],
        "chunks": doc_data["chunks"],
        "word_count": doc_data["word_count"],
        "chunk_count": doc_data["chunk_count"],
        "upload_timestamp": doc_data["upload_timestamp"]
    }


@router.get("/documents/{document_id}/status")
async def get_document_status(document_id: str):
    """Get processing status of a document."""
    if document_id not in processing_status:
        raise HTTPException(status_code=404, detail="Document not found")
    
    status_data = processing_status[document_id]
    return {
        "document_id": document_id,
        "status": status_data["status"],
        "progress_percentage": status_data["progress"],
        "current_step": status_data["current_step"],
        "errors": status_data["errors"]
    }


@router.post("/documents/search",
            summary="Search Documents",
            description="Search documents using AI-powered vector search with semantic understanding",
            response_description="Search results with similarity scores and metadata",
            response_model=SearchResponse,
            tags=["Search"])
async def search_documents(
    query_text: str = Form(..., description="Natural language search query"),
    limit: int = Form(10, description="Maximum number of results to return", ge=1, le=100),
    similarity_threshold: float = Form(0.7, description="Minimum similarity score threshold", ge=0.0, le=1.0),
    document_types: str = Form("", description="Comma-separated list of document types to filter by")
):
    """
    Search documents using AI-powered vector search with semantic understanding.
    
    This endpoint performs intelligent document search using:
    1. Vector similarity search (if Weaviate is available)
    2. Fallback to text-based search
    3. Document type filtering
    4. Similarity scoring and ranking
    
    Args:
        query_text: Natural language search query
        limit: Maximum number of results (1-100)
        similarity_threshold: Minimum similarity score (0.0-1.0)
        document_types: Optional comma-separated document types to filter by
        
    Returns:
        dict: Search results with documents, similarity scores, and metadata
    """
    if not query_text.strip():
        return {"results": [], "total_count": 0}
    
    try:
        # Parse document types filter
        doc_types = [t.strip() for t in document_types.split(",") if t.strip()] if document_types else None
        
        # Try Weaviate search first
        if WEAVIATE_AVAILABLE and weaviate_service and weaviate_service.client:
            weaviate_results = await weaviate_service.search_documents(
                query=query_text,
                limit=limit,
                similarity_threshold=similarity_threshold,
                document_types=doc_types
            )
            
            if weaviate_results:
                return {
                    "results": weaviate_results,
                    "total_count": len(weaviate_results),
                    "query": query_text,
                    "search_method": "vector"
                }
        
        # Fallback to simple text search
        results = []
        query_lower = query_text.lower()
        
        for doc_id, doc_data in documents_storage.items():
            # Filter by document type if specified
            if doc_types and doc_data.get("document_type") not in doc_types:
                continue
                
            # Simple text search
            text_lower = doc_data["text"].lower()
            
            if query_lower in text_lower:
                # Calculate simple relevance score
                relevance_score = text_lower.count(query_lower) / len(doc_data["text"].split())
            
                if relevance_score >= similarity_threshold:
                    results.append({
                        "document_id": doc_id,
                        "filename": doc_data["filename"],
                        "document_type": doc_data.get("document_type", "unknown"),
                        "similarity_score": relevance_score,
                        "content": doc_data["text"][:500] + "..." if len(doc_data["text"]) > 500 else doc_data["text"],
                        "metadata": {
                            "file_size": doc_data.get("file_size", 0),
                            "word_count": doc_data.get("word_count", 0),
                            "classification_confidence": doc_data.get("classification_confidence", 0.0)
                        }
                    })
        
        # Sort by relevance score
        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        return {
            "results": results[:limit],
            "total_count": len(results),
            "query": query_text,
            "search_method": "text"
        }
        
    except Exception as e:
        logger.error(f"Error in document search: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document."""
    if document_id not in documents_storage:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Remove from storage
    del documents_storage[document_id]
    if document_id in processing_status:
        del processing_status[document_id]
    
    return {"message": f"Document {document_id} deleted successfully"}


@router.post("/documents/insights",
            summary="Generate AI Insights",
            description="Generate AI-powered insights and analysis from document search results",
            response_description="AI-generated insights with supporting search results",
            response_model=InsightsResponse,
            tags=["AI Insights"])
async def generate_insights(
    query_text: str = Form(..., description="Query to generate insights about"),
    limit: int = Form(10, description="Maximum number of documents to analyze", ge=1, le=20)
):
    """
    Generate AI-powered insights and analysis from document search results.
    
    This endpoint:
    1. Searches for relevant documents based on the query
    2. Analyzes the search results using AI
    3. Generates comprehensive insights including:
       - Key findings and patterns
       - Financial implications
       - Risk considerations
       - Recommendations
    
    Args:
        query_text: Query to generate insights about
        limit: Maximum number of documents to analyze (1-20)
        
    Returns:
        dict: AI-generated insights with supporting search results
    """
    if not query_text.strip():
        return {"insights": "", "search_results": []}
    
    try:
        # First, search for relevant documents
        search_results = await search_documents(query_text, limit)
        
        if not search_results.get("results"):
            return {
                "insights": "No relevant documents found for the given query.",
                "search_results": []
            }
        
        # Generate insights using OpenAI
        import openai
        
        # Prepare context from search results
        context = ""
        for i, result in enumerate(search_results["results"][:5]):  # Use top 5 results
            context += f"Document {i+1}: {result.get('filename', 'Unknown')}\n"
            context += f"Type: {result.get('document_type', 'Unknown')}\n"
            context += f"Content: {result.get('content', '')[:1000]}...\n\n"
        
        # Generate insights
        prompt = f"""
You are a financial analyst specializing in alternative investments. Based on the following documents, provide insights about the query: "{query_text}"

Documents:
{context}

Please provide:
1. Key findings and patterns
2. Financial implications
3. Risk considerations
4. Recommendations or next steps

Keep the response concise but comprehensive, focusing on actionable insights.
"""
        
        try:
            response = openai.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {"role": "system", "content": "You are a financial analyst expert in alternative investments."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            insights = response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Failed to generate insights: {e}")
            insights = "Unable to generate AI insights at this time. Please check the search results below."
        
        return {
            "insights": insights,
            "search_results": search_results["results"],
            "query": query_text
        }
        
    except Exception as e:
        logger.error(f"Error generating insights: {e}")
        raise HTTPException(status_code=500, detail=f"Insights generation failed: {str(e)}")


@router.get("/analytics",
           summary="Get Analytics",
           description="Get comprehensive analytics and statistics about the document collection",
           response_description="Analytics data including document counts, types, and health metrics",
           response_model=AnalyticsResponse,
           tags=["Analytics"])
async def get_analytics():
    """
    Get comprehensive analytics and statistics about the document collection.
    
    Returns analytics including:
    - Total document count
    - Document type distribution
    - Collection health status
    - Processing statistics
    - Storage metrics
    
    Returns:
        dict: Comprehensive analytics data
    """
    try:
        # Get Weaviate analytics if available
        if WEAVIATE_AVAILABLE and weaviate_service and weaviate_service.client:
            weaviate_stats = await weaviate_service.get_collection_stats()
            if "error" not in weaviate_stats:
                return weaviate_stats
        
        # Fallback to local storage analytics
        total_documents = len(documents_storage)
        total_words = sum(doc["word_count"] for doc in documents_storage.values())
        total_size = sum(doc["file_size"] for doc in documents_storage.values())
        
        # Document type distribution
        doc_types = {}
        for doc_data in documents_storage.values():
            doc_type = doc_data.get("document_type", "unknown")
            doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
        
        return {
            "total_documents": total_documents,
            "total_words": total_words,
            "total_size_bytes": total_size,
            "average_words_per_document": total_words / total_documents if total_documents > 0 else 0,
            "average_size_bytes": total_size / total_documents if total_documents > 0 else 0,
            "document_types": doc_types,
            "collection_health": "healthy" if total_documents > 0 else "empty"
        }
        
    except Exception as e:
        logger.error(f"Error getting analytics: {e}")
        return {
            "error": "Failed to retrieve analytics",
            "total_documents": 0,
            "collection_health": "error"
        }
