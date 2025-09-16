"""AI-powered document classification service using OpenAI."""

import logging
import json
from typing import Dict, Any, Optional, Tuple
import openai
from ..models import DocumentType

logger = logging.getLogger(__name__)


class AIClassifier:
    
    def __init__(self, api_key: str = None):
        """Initialize the AI classifier."""
        self.api_key = api_key or openai.api_key
        self.client = None
        self.model = "gpt-4-turbo-preview"
        
        # Initialize client only if API key is available
        if self.api_key:
            try:
                self.client = openai.OpenAI(api_key=self.api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
                self.client = None
        
        self.classification_prompt = """
You are an expert financial document classifier specializing in alternative investment documents.

Analyze the following document text and classify it into one of these categories:
1. CAPITAL_CALL_NOTICE - Documents requesting capital contributions from limited partners
2. DISTRIBUTION_NOTICE - Documents announcing distributions to limited partners  
3. VALUATION_REPORT - Documents containing asset valuations and methodologies
4. QUARTERLY_UPDATE - Quarterly performance updates and portfolio reports
5. UNKNOWN - Documents that don't fit the above categories

Document text:
{text}

Respond with a JSON object containing:
- "document_type": one of the categories above
- "confidence": confidence score between 0.0 and 1.0
- "reasoning": brief explanation of the classification decision
- "key_indicators": list of key phrases or patterns that led to this classification

Example response:
{
    "document_type": "CAPITAL_CALL_NOTICE",
    "confidence": 0.95,
    "reasoning": "Document contains explicit request for capital contribution with call amount and due date",
    "key_indicators": ["capital call", "contribution request", "call amount", "due date"]
}
"""

    async def classify_document(self, text: str) -> Tuple[DocumentType, float, Dict[str, Any]]:
        
        try:
            # Check if client is available
            if not self.client:
                logger.warning("OpenAI client not available, using fallback classification")
                return self._fallback_classification(text)
            
            max_chars = 8000
            if len(text) > max_chars:
                text = text[:max_chars] + "..."
            
            prompt = self.classification_prompt.format(text=text)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a financial document classification expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # Low temperature for consistent classification
                max_tokens=500
            )
            
            content = response.choices[0].message.content.strip()
            
            try:
                start_idx = content.find('{')
                end_idx = content.rfind('}') + 1
                json_str = content[start_idx:end_idx]
                
                result = json.loads(json_str)
                
                # Map to enum
                doc_type_str = result.get("document_type", "UNKNOWN").upper()
                doc_type = DocumentType(doc_type_str.lower())
                confidence = float(result.get("confidence", 0.0))
                
                metadata = {
                    "reasoning": result.get("reasoning", ""),
                    "key_indicators": result.get("key_indicators", [])
                }
                
                logger.info(f"Document classified as {doc_type} with confidence {confidence}")
                return doc_type, confidence, metadata
                
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.error(f"Failed to parse classification response: {e}")
                logger.error(f"Raw response: {content}")
                return DocumentType.UNKNOWN, 0.0, {"error": "Failed to parse classification response"}
                
        except Exception as e:
            logger.error(f"Error in document classification: {e}")
            return DocumentType.UNKNOWN, 0.0, {"error": str(e)}

    def _fallback_classification(self, text: str) -> Tuple[DocumentType, float, Dict[str, Any]]:
        """Fallback classification when OpenAI is not available."""
        text_lower = text.lower()
        
        # Simple keyword-based classification
        if any(keyword in text_lower for keyword in ['capital call', 'call notice', 'contribution request']):
            return DocumentType.CAPITAL_CALL_NOTICE, 0.7, {"reasoning": "Keyword-based classification", "key_indicators": ["capital call"]}
        elif any(keyword in text_lower for keyword in ['distribution', 'distribution notice', 'return of capital']):
            return DocumentType.DISTRIBUTION_NOTICE, 0.7, {"reasoning": "Keyword-based classification", "key_indicators": ["distribution"]}
        elif any(keyword in text_lower for keyword in ['valuation', 'valuation report', 'asset valuation']):
            return DocumentType.VALUATION_REPORT, 0.7, {"reasoning": "Keyword-based classification", "key_indicators": ["valuation"]}
        elif any(keyword in text_lower for keyword in ['quarterly', 'quarterly update', 'performance update']):
            return DocumentType.QUARTERLY_UPDATE, 0.7, {"reasoning": "Keyword-based classification", "key_indicators": ["quarterly"]}
        else:
            return DocumentType.UNKNOWN, 0.5, {"reasoning": "No matching keywords found", "key_indicators": []}

    def classify_document_sync(self, text: str) -> Tuple[DocumentType, float, Dict[str, Any]]:
        """Synchronous version of classify_document."""
        import asyncio
        try:
            # Check if we're already in an event loop
            loop = asyncio.get_running_loop()
            # If we're in a loop, create a new task
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.classify_document(text))
                return future.result()
        except RuntimeError:
            # No event loop running, safe to use asyncio.run
            return asyncio.run(self.classify_document(text))


# Global instance
ai_classifier = AIClassifier()
