"""AI-powered field extraction service using OpenAI."""

import logging
import json
from typing import Dict, Any, Optional, Union
import openai
from ..models import (
    DocumentType, CapitalCallData, DistributionData, 
    ValuationData, QuarterlyUpdateData, ExtractedData
)

logger = logging.getLogger(__name__)


class AIFieldExtractor:
    """AI-powered field extractor using OpenAI GPT-4."""
    
    def __init__(self, api_key: str = None):
        """Initialize the AI field extractor."""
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
        
        # Field extraction prompts for each document type
        self.extraction_prompts = {
            DocumentType.CAPITAL_CALL_NOTICE: """
Extract the following fields from this Capital Call Notice document:

Required fields:
- fund_id: Fund identifier (e.g., "Fund ABC-2023")
- call_date: Call date in YYYY-MM-DD format
- lp_id: Limited Partner ID (e.g., "LP-001")
- call_amount: Call amount as a number
- currency: Currency code (e.g., "USD", "EUR")
- call_number: Call number or reference

Document text:
{text}

Respond with a JSON object containing the extracted fields and confidence scores:
{
    "fund_id": {"value": "extracted_value", "confidence": 0.95},
    "call_date": {"value": "2024-01-15", "confidence": 0.90},
    "lp_id": {"value": "extracted_value", "confidence": 0.85},
    "call_amount": {"value": 1000000, "confidence": 0.95},
    "currency": {"value": "USD", "confidence": 0.90},
    "call_number": {"value": "extracted_value", "confidence": 0.80}
}

If a field cannot be found, set value to null and confidence to 0.0.
""",
            
            DocumentType.DISTRIBUTION_NOTICE: """
Extract the following fields from this Distribution Notice document:

Required fields:
- fund_id: Fund identifier
- distribution_date: Distribution date in YYYY-MM-DD format
- lp_id: Limited Partner ID
- distribution_amount: Distribution amount as a number
- distribution_type: Type of distribution (ROC, CI, etc.)

Document text:
{text}

Respond with a JSON object containing the extracted fields and confidence scores:
{
    "fund_id": {"value": "extracted_value", "confidence": 0.95},
    "distribution_date": {"value": "2024-01-15", "confidence": 0.90},
    "lp_id": {"value": "extracted_value", "confidence": 0.85},
    "distribution_amount": {"value": 500000, "confidence": 0.95},
    "distribution_type": {"value": "ROC", "confidence": 0.80}
}

If a field cannot be found, set value to null and confidence to 0.0.
""",
            
            DocumentType.VALUATION_REPORT: """
Extract the following fields from this Valuation Report document:

Required fields:
- valuation_date: Valuation date in YYYY-MM-DD format
- methodology: Valuation methodology used
- discount_rate: Discount rate as a number (if applicable)
- multiples: Valuation multiples as key-value pairs
- final_valuation: Final valuation amount as a number

Document text:
{text}

Respond with a JSON object containing the extracted fields and confidence scores:
{
    "valuation_date": {"value": "2024-01-15", "confidence": 0.90},
    "methodology": {"value": "DCF Analysis", "confidence": 0.85},
    "discount_rate": {"value": 0.12, "confidence": 0.80},
    "multiples": {"value": {"EV/Revenue": 2.5, "EV/EBITDA": 8.0}, "confidence": 0.75},
    "final_valuation": {"value": 10000000, "confidence": 0.90}
}

If a field cannot be found, set value to null and confidence to 0.0.
""",
            
            DocumentType.QUARTERLY_UPDATE: """
Extract the following fields from this Quarterly Update document:

Required fields:
- quarter: Quarter (e.g., "Q1", "Q2", "Q3", "Q4")
- year: Year as a number
- kpis: Key performance indicators as key-value pairs
- narrative_highlights: List of narrative highlights

Document text:
{text}

Respond with a JSON object containing the extracted fields and confidence scores:
{
    "quarter": {"value": "Q1", "confidence": 0.95},
    "year": {"value": 2024, "confidence": 0.90},
    "kpis": {"value": {"IRR": "15.2%", "TVPI": "1.8x"}, "confidence": 0.85},
    "narrative_highlights": {"value": ["Strong portfolio performance", "New investments"], "confidence": 0.80}
}

If a field cannot be found, set value to null and confidence to 0.0.
"""
        }

    async def extract_fields(self, text: str, document_type: DocumentType) -> ExtractedData:
        """
        Extract structured fields from document text based on document type.
        
        Args:
            text: Document text to extract from
            document_type: Type of document to extract fields for
            
        Returns:
            ExtractedData object with extracted fields
        """
        try:
            # Check if client is available
            if not self.client:
                logger.warning("OpenAI client not available, using fallback extraction")
                return self._fallback_extraction(text, document_type)
            
            if document_type not in self.extraction_prompts:
                logger.warning(f"No extraction prompt for document type: {document_type}")
                return ExtractedData()
            
            # Truncate text if too long
            max_chars = 12000
            if len(text) > max_chars:
                text = text[:max_chars] + "..."
            
            prompt = self.extraction_prompts[document_type].format(text=text)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a financial data extraction expert specializing in alternative investment documents."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # Low temperature for consistent extraction
                max_tokens=1000
            )
            
            # Parse the response
            content = response.choices[0].message.content.strip()
            
            try:
                # Find JSON in the response
                start_idx = content.find('{')
                end_idx = content.rfind('}') + 1
                json_str = content[start_idx:end_idx]
                
                result = json.loads(json_str)
                
                # Extract fields based on document type
                if document_type == DocumentType.CAPITAL_CALL_NOTICE:
                    return self._extract_capital_call_data(result)
                elif document_type == DocumentType.DISTRIBUTION_NOTICE:
                    return self._extract_distribution_data(result)
                elif document_type == DocumentType.VALUATION_REPORT:
                    return self._extract_valuation_data(result)
                elif document_type == DocumentType.QUARTERLY_UPDATE:
                    return self._extract_quarterly_update_data(result)
                else:
                    return ExtractedData()
                    
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.error(f"Failed to parse extraction response: {e}")
                logger.error(f"Raw response: {content}")
                return ExtractedData()
                
        except Exception as e:
            logger.error(f"Error in field extraction: {e}")
            return ExtractedData()

    def _extract_capital_call_data(self, result: Dict[str, Any]) -> ExtractedData:
        """Extract capital call data from AI response."""
        try:
            data = CapitalCallData()
            confidence_scores = {}
            
            for field_name, field_data in result.items():
                if isinstance(field_data, dict) and "value" in field_data and "confidence" in field_data:
                    value = field_data["value"]
                    confidence = field_data["confidence"]
                    confidence_scores[field_name] = confidence
                    
                    if value is not None:
                        if field_name == "fund_id":
                            data.fund_id = str(value)
                        elif field_name == "call_date":
                            from datetime import datetime
                            try:
                                data.call_date = datetime.fromisoformat(value)
                            except:
                                pass
                        elif field_name == "lp_id":
                            data.lp_id = str(value)
                        elif field_name == "call_amount":
                            data.call_amount = float(value)
                        elif field_name == "currency":
                            data.currency = str(value)
                        elif field_name == "call_number":
                            data.call_number = str(value)
            
            data.confidence_scores = confidence_scores
            return ExtractedData(capital_call=data)
            
        except Exception as e:
            logger.error(f"Error extracting capital call data: {e}")
            return ExtractedData()

    def _extract_distribution_data(self, result: Dict[str, Any]) -> ExtractedData:
        """Extract distribution data from AI response."""
        try:
            data = DistributionData()
            confidence_scores = {}
            
            for field_name, field_data in result.items():
                if isinstance(field_data, dict) and "value" in field_data and "confidence" in field_data:
                    value = field_data["value"]
                    confidence = field_data["confidence"]
                    confidence_scores[field_name] = confidence
                    
                    if value is not None:
                        if field_name == "fund_id":
                            data.fund_id = str(value)
                        elif field_name == "distribution_date":
                            from datetime import datetime
                            try:
                                data.distribution_date = datetime.fromisoformat(value)
                            except:
                                pass
                        elif field_name == "lp_id":
                            data.lp_id = str(value)
                        elif field_name == "distribution_amount":
                            data.distribution_amount = float(value)
                        elif field_name == "distribution_type":
                            data.distribution_type = str(value)
            
            data.confidence_scores = confidence_scores
            return ExtractedData(distribution=data)
            
        except Exception as e:
            logger.error(f"Error extracting distribution data: {e}")
            return ExtractedData()

    def _extract_valuation_data(self, result: Dict[str, Any]) -> ExtractedData:
        """Extract valuation data from AI response."""
        try:
            data = ValuationData()
            confidence_scores = {}
            
            for field_name, field_data in result.items():
                if isinstance(field_data, dict) and "value" in field_data and "confidence" in field_data:
                    value = field_data["value"]
                    confidence = field_data["confidence"]
                    confidence_scores[field_name] = confidence
                    
                    if value is not None:
                        if field_name == "valuation_date":
                            from datetime import datetime
                            try:
                                data.valuation_date = datetime.fromisoformat(value)
                            except:
                                pass
                        elif field_name == "methodology":
                            data.methodology = str(value)
                        elif field_name == "discount_rate":
                            data.discount_rate = float(value)
                        elif field_name == "multiples":
                            data.multiples = value if isinstance(value, dict) else None
                        elif field_name == "final_valuation":
                            data.final_valuation = float(value)
            
            data.confidence_scores = confidence_scores
            return ExtractedData(valuation=data)
            
        except Exception as e:
            logger.error(f"Error extracting valuation data: {e}")
            return ExtractedData()

    def _extract_quarterly_update_data(self, result: Dict[str, Any]) -> ExtractedData:
        """Extract quarterly update data from AI response."""
        try:
            data = QuarterlyUpdateData()
            confidence_scores = {}
            
            for field_name, field_data in result.items():
                if isinstance(field_data, dict) and "value" in field_data and "confidence" in field_data:
                    value = field_data["value"]
                    confidence = field_data["confidence"]
                    confidence_scores[field_name] = confidence
                    
                    if value is not None:
                        if field_name == "quarter":
                            data.quarter = str(value)
                        elif field_name == "year":
                            data.year = int(value)
                        elif field_name == "kpis":
                            data.kpis = value if isinstance(value, dict) else None
                        elif field_name == "narrative_highlights":
                            data.narrative_highlights = value if isinstance(value, list) else None
            
            data.confidence_scores = confidence_scores
            return ExtractedData(quarterly_update=data)
            
        except Exception as e:
            logger.error(f"Error extracting quarterly update data: {e}")
            return ExtractedData()

    def _fallback_extraction(self, text: str, document_type: DocumentType) -> ExtractedData:
        """Fallback extraction when OpenAI is not available."""
        # Return empty extracted data with low confidence
        if document_type == DocumentType.CAPITAL_CALL_NOTICE:
            return ExtractedData(capital_call=CapitalCallData(
                confidence_scores={"fallback": 0.3}
            ))
        elif document_type == DocumentType.DISTRIBUTION_NOTICE:
            return ExtractedData(distribution=DistributionData(
                confidence_scores={"fallback": 0.3}
            ))
        elif document_type == DocumentType.VALUATION_REPORT:
            return ExtractedData(valuation=ValuationData(
                confidence_scores={"fallback": 0.3}
            ))
        elif document_type == DocumentType.QUARTERLY_UPDATE:
            return ExtractedData(quarterly_update=QuarterlyUpdateData(
                confidence_scores={"fallback": 0.3}
            ))
        else:
            return ExtractedData()

    def extract_fields_sync(self, text: str, document_type: DocumentType) -> ExtractedData:
        """Synchronous version of extract_fields."""
        import asyncio
        try:
            # Check if we're already in an event loop
            loop = asyncio.get_running_loop()
            # If we're in a loop, create a new task
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.extract_fields(text, document_type))
                return future.result()
        except RuntimeError:
            # No event loop running, safe to use asyncio.run
            return asyncio.run(self.extract_fields(text, document_type))


# Global instance
ai_field_extractor = AIFieldExtractor()
