"""Enhanced document processor with AI integration."""

import logging
import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
import PyPDF2
from io import BytesIO
from datetime import datetime
import asyncio
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor, as_completed

from .ai_classifier import ai_classifier
from .ai_field_extractor import ai_field_extractor
try:
    from .weaviate_service import weaviate_service
    WEAVIATE_AVAILABLE = True
except ImportError:
    WEAVIATE_AVAILABLE = False
    weaviate_service = None
from ..models import DocumentType, ProcessingStatus

logger = logging.getLogger(__name__)


class SimpleDocumentProcessor:
    """Enhanced document processor with parallel processing capabilities."""
    
    def __init__(self):
        """Initialize the document processor."""
        self.max_file_size = 50 * 1024 * 1024  # 50MB
        self.allowed_extensions = {'.pdf'}
        # Configure thread pool for parallel processing
        self.max_workers = min(4, os.cpu_count() or 2)  # Use up to 4 workers or CPU count
        logger.info(f"Initialized document processor with {self.max_workers} parallel workers")
    
    def validate_file(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Validate uploaded file."""
        errors = []
        
        # Check file size
        if len(file_content) > self.max_file_size:
            errors.append(f"File size {len(file_content)} bytes exceeds maximum {self.max_file_size} bytes")
        
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in self.allowed_extensions:
            errors.append(f"File type {file_ext} not allowed. Allowed types: {', '.join(self.allowed_extensions)}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    def extract_text(self, file_content: bytes) -> str:
        """Extract text from PDF file."""
        try:
            logger.info("Initializing PDF reader")
            pdf_reader = PyPDF2.PdfReader(BytesIO(file_content))
            logger.info(f"PDF has {len(pdf_reader.pages)} pages")
            
            text = ""
            for i, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                        logger.debug(f"Extracted text from page {i+1}: {len(page_text)} characters")
                    else:
                        logger.warning(f"No text extracted from page {i+1}")
                except Exception as e:
                    logger.warning(f"Error extracting text from page {i+1}: {e}")
                    continue
            
            extracted_text = text.strip()
            logger.info(f"Text extraction completed, total length: {len(extracted_text)} characters")
            return extracted_text
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}", exc_info=True)
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
        """Split text into chunks for processing."""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings
                for i in range(end, max(start + chunk_size - 100, start), -1):
                    if text[i] in '.!?':
                        end = i + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
            if start >= len(text):
                break
        
        return chunks

    def _classify_document_worker(self, text: str) -> tuple:
        """Worker function for document classification."""
        try:
            logger.info("Starting parallel document classification")
            doc_type, confidence, metadata = ai_classifier.classify_document_sync(text)
            logger.info(f"Parallel classification completed: {doc_type} (confidence: {confidence})")
            return ("classification", doc_type, confidence, metadata, None)
        except Exception as e:
            logger.error(f"Parallel classification failed: {e}")
            return ("classification", None, None, None, str(e))

    def _extract_fields_worker(self, text: str, doc_type) -> tuple:
        """Worker function for field extraction."""
        try:
            logger.info("Starting parallel field extraction")
            extracted_data = ai_field_extractor.extract_fields_sync(text, doc_type)
            logger.info("Parallel field extraction completed")
            return ("extraction", extracted_data, None)
        except Exception as e:
            logger.error(f"Parallel field extraction failed: {e}")
            return ("extraction", None, str(e))

    def _process_chunks_parallel(self, chunks: list[str]) -> list[Dict[str, Any]]:
        """Process text chunks in parallel for better performance."""
        logger.info(f"Processing {len(chunks)} chunks in parallel")
        
        def process_chunk(chunk_data):
            chunk_idx, chunk_text = chunk_data
            try:
                # Simple processing for each chunk
                return {
                    "chunk_index": chunk_idx,
                    "text": chunk_text,
                    "word_count": len(chunk_text.split()),
                    "char_count": len(chunk_text),
                    "processed": True
                }
            except Exception as e:
                logger.error(f"Error processing chunk {chunk_idx}: {e}")
                return {
                    "chunk_index": chunk_idx,
                    "text": chunk_text,
                    "word_count": 0,
                    "char_count": 0,
                    "processed": False,
                    "error": str(e)
                }
        
        # Process chunks in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            chunk_data = [(i, chunk) for i, chunk in enumerate(chunks)]
            results = list(executor.map(process_chunk, chunk_data))
        
        logger.info(f"Parallel chunk processing completed: {len(results)} chunks processed")
        return results
    
    def process_document(self, file_content: bytes, filename: str) -> Optional[Dict[str, Any]]:
        """Process a document with AI classification and field extraction."""
        logger.info(f"Starting document processing for: {filename}")
        logger.info(f"File size: {len(file_content)} bytes")
        
        try:
            # Validate file
            logger.info(f"Validating file: {filename}")
            validation = self.validate_file(file_content, filename)
            if not validation["valid"]:
                logger.error(f"File validation failed for {filename}: {validation['errors']}")
                return None
            logger.info(f"File validation passed for: {filename}")
            
            # Extract text
            logger.info(f"Extracting text from: {filename}")
            text = self.extract_text(file_content)
            if not text:
                logger.warning(f"No text extracted from document: {filename}")
                return None
            logger.info(f"Text extraction successful for {filename}, extracted {len(text)} characters")
            
            # Chunk text
            logger.info(f"Chunking text for: {filename}")
            chunks = self.chunk_text(text)
            logger.info(f"Text chunked into {len(chunks)} chunks for: {filename}")
            
            # Process chunks in parallel
            logger.info(f"Starting parallel chunk processing for: {filename}")
            processed_chunks = self._process_chunks_parallel(chunks)
            logger.info(f"Parallel chunk processing completed for: {filename}")
            
            # Parallel AI Classification and Field Extraction
            logger.info(f"Starting parallel AI processing for: {filename}")
            
            # Use ThreadPoolExecutor for parallel AI operations
            with ThreadPoolExecutor(max_workers=2) as executor:
                # Submit both tasks in parallel
                classification_future = executor.submit(self._classify_document_worker, text)
                
                # Wait for classification to complete first (field extraction depends on it)
                classification_result = classification_future.result()
                task_type, doc_type, confidence, classification_metadata, classification_error = classification_result
                
                if classification_error:
                    logger.error(f"Classification failed for {filename}: {classification_error}")
                    # Use fallback classification
                    doc_type, confidence, classification_metadata = ai_classifier._fallback_classification(text)
                    logger.info(f"Using fallback classification for {filename}: {doc_type} (confidence: {confidence})")
                else:
                    logger.info(f"Classification completed for {filename}: {doc_type} (confidence: {confidence})")
                
                # Now start field extraction in parallel with other tasks
                extraction_future = executor.submit(self._extract_fields_worker, text, doc_type)
                extraction_result = extraction_future.result()
                
                task_type, extracted_data, extraction_error = extraction_result
                
                if extraction_error:
                    logger.error(f"Field extraction failed for {filename}: {extraction_error}")
                    # Use fallback extraction
                    extracted_data = ai_field_extractor._fallback_extraction(text, doc_type)
                    logger.info(f"Using fallback field extraction for: {filename}")
                else:
                    logger.info(f"Field extraction completed for: {filename}")
            
            logger.info(f"Parallel AI processing completed for: {filename}")
            
            # Prepare document data for storage
            document_data = {
                "filename": filename,
                "file_size": len(file_content),
                "text": text,
                "chunks": chunks,
                "processed_chunks": processed_chunks,
                "chunk_count": len(chunks),
                "word_count": len(text.split()),
                "document_type": doc_type.value,
                "classification_confidence": confidence,
                "classification_metadata": classification_metadata,
                "extracted_data": self._serialize_extracted_data(extracted_data),
                "processing_timestamp": datetime.utcnow().isoformat(),
                "parallel_processing": {
                    "chunks_processed_parallel": len(processed_chunks),
                    "ai_operations_parallel": True,
                    "max_workers_used": self.max_workers
                }
            }
            
            # Store in Weaviate (if available)
            logger.info(f"Attempting to store document in Weaviate: {filename}")
            try:
                if WEAVIATE_AVAILABLE and weaviate_service and weaviate_service.client:
                    weaviate_service.add_document(document_data)
                    logger.info(f"Document stored in Weaviate: {filename}")
                else:
                    logger.info(f"Weaviate not available, skipping storage for: {filename}")
            except Exception as e:
                logger.warning(f"Failed to store in Weaviate for {filename}: {e}")
            
            logger.info(f"Document processing completed successfully for: {filename}")
            return document_data
            
        except Exception as e:
            logger.error(f"Error processing document {filename}: {e}", exc_info=True)
            return None

    def _serialize_extracted_data(self, extracted_data) -> str:
        """Serialize extracted data to JSON string."""
        try:
            data_dict = {}
            if extracted_data.capital_call:
                data_dict["capital_call"] = extracted_data.capital_call.dict()
            if extracted_data.distribution:
                data_dict["distribution"] = extracted_data.distribution.dict()
            if extracted_data.valuation:
                data_dict["valuation"] = extracted_data.valuation.dict()
            if extracted_data.quarterly_update:
                data_dict["quarterly_update"] = extracted_data.quarterly_update.dict()
            
            return json.dumps(data_dict, default=str)
        except Exception as e:
            logger.error(f"Failed to serialize extracted data: {e}")
            return "{}"

    def process_documents_parallel(self, documents: list[tuple[bytes, str]]) -> list[Optional[Dict[str, Any]]]:
        """
        Process multiple documents in parallel for better CPU utilization.
        
        Args:
            documents: List of tuples (file_content, filename)
            
        Returns:
            List of processing results (None for failed documents)
        """
        logger.info(f"Starting parallel processing of {len(documents)} documents")
        
        def process_single_document(doc_data):
            file_content, filename = doc_data
            try:
                logger.info(f"Processing document in parallel: {filename}")
                result = self.process_document(file_content, filename)
                if result:
                    logger.info(f"Parallel processing completed for: {filename}")
                else:
                    logger.error(f"Parallel processing failed for: {filename}")
                return result
            except Exception as e:
                logger.error(f"Error in parallel processing for {filename}: {e}", exc_info=True)
                return None
        
        # Process documents in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all documents for parallel processing
            future_to_doc = {
                executor.submit(process_single_document, doc): doc 
                for doc in documents
            }
            
            results = []
            for future in as_completed(future_to_doc):
                doc = future_to_doc[future]
                try:
                    result = future.result()
                    results.append((doc[1], result))  # (filename, result)
                except Exception as e:
                    logger.error(f"Future failed for {doc[1]}: {e}")
                    results.append((doc[1], None))
        
        # Sort results by original order
        results_dict = {filename: result for filename, result in results}
        ordered_results = [results_dict.get(filename, None) for _, filename in documents]
        
        logger.info(f"Parallel processing completed: {len([r for r in ordered_results if r is not None])}/{len(documents)} successful")
        return ordered_results


# Global instance
simple_document_processor = SimpleDocumentProcessor()
