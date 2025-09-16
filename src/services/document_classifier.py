"""Document classification service using OpenAI for document type detection."""

import logging
from typing import Optional, Dict, Any
import openai
from openai import OpenAI

from ..config import settings
from ..models import Document, DocumentType

logger = logging.getLogger(__name__)


class DocumentClassifier:
    """Service for classifying document types using OpenAI."""
    
    def __init__(self):
        """Initialize document classifier."""
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.classification_prompt = self._build_classification_prompt()
    
    def _build_classification_prompt(self) -> str:
        """Build the classification prompt for OpenAI."""
        return """
You are a financial document classifier specializing in alternative investment documents.

Classify the following document into one of these categories:
1. capital_call_notice - Capital Call Notice documents
2. distribution_notice - Distribution Notice documents  
3. valuation_report - Valuation Reports
4. quarterly_update - Quarterly Updates and Reports
5. unknown - If the document doesn't fit any of the above categories

Consider these key indicators:
- Capital Call Notice: Contains terms like "capital call", "call amount", "call date", "LP ID", "fund ID"
- Distribution Notice: Contains terms like "distribution", "distribution amount", "ROC", "CI", "return of capital"
- Valuation Report: Contains terms like "valuation", "discount rate", "multiples", "methodology"
- Quarterly Update: Contains terms like "quarterly", "Q1", "Q2", "Q3", "Q4", "performance", "update"

Respond with ONLY the category name (e.g., "capital_call_notice") and a confidence score from 0.0 to 1.0.

Format: category_name|confidence_score

Document content:
"""
    
    async def classify_document(self, document: Document) -> Dict[str, Any]:
        """Classify a document and return type with confidence score."""
        try:
            # Prepare the full prompt
            full_prompt = self.classification_prompt + document.content[:4000]  # Limit content length
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a financial document classifier."},
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.1,
                max_tokens=50
            )
            
            # Parse response
            result_text = response.choices[0].message.content.strip()
            
            # Split category and confidence
            if "|" in result_text:
                category, confidence_str = result_text.split("|", 1)
                category = category.strip()
                confidence = float(confidence_str.strip())
            else:
                category = result_text.strip()
                confidence = 0.5  # Default confidence if not provided
            
            # Map to DocumentType enum
            document_type = self._map_to_document_type(category)
            
            result = {
                "document_type": document_type,
                "confidence": confidence,
                "raw_response": result_text
            }
            
            logger.info(f"Classified document as {document_type} with confidence {confidence}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to classify document: {e}")
            return {
                "document_type": DocumentType.UNKNOWN,
                "confidence": 0.0,
                "error": str(e)
            }
    
    def _map_to_document_type(self, category: str) -> DocumentType:
        """Map string category to DocumentType enum."""
        category_lower = category.lower().strip()
        
        if "capital_call" in category_lower:
            return DocumentType.CAPITAL_CALL_NOTICE
        elif "distribution" in category_lower:
            return DocumentType.DISTRIBUTION_NOTICE
        elif "valuation" in category_lower:
            return DocumentType.VALUATION_REPORT
        elif "quarterly" in category_lower or "update" in category_lower:
            return DocumentType.QUARTERLY_UPDATE
        else:
            return DocumentType.UNKNOWN
    
    async def batch_classify(self, documents: list[Document]) -> Dict[str, Dict[str, Any]]:
        """Classify multiple documents in batch."""
        results = {}
        
        for document in documents:
            result = await self.classify_document(document)
            results[str(document.metadata.document_id)] = result
        
        return results


# Global classifier instance
document_classifier = DocumentClassifier()
