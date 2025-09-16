"""Field extraction service using OpenAI for structured data extraction."""

import logging
import json
from typing import Optional, Dict, Any
from openai import OpenAI

from ..config import settings
from ..models import (
    Document, DocumentType, ExtractedData, 
    CapitalCallData, DistributionData, ValuationData, QuarterlyUpdateData
)

logger = logging.getLogger(__name__)


class FieldExtractor:
    """Service for extracting structured fields from documents using OpenAI."""
    
    def __init__(self):
        """Initialize field extractor."""
        self.client = OpenAI(api_key=settings.openai_api_key)
    
    async def extract_fields(self, document: Document) -> Optional[ExtractedData]:
        """Extract structured fields based on document type."""
        try:
            if not document.metadata.document_type:
                logger.warning("Document type not set, cannot extract fields")
                return None
            
            # Route to appropriate extraction method
            if document.metadata.document_type == DocumentType.CAPITAL_CALL_NOTICE:
                return await self._extract_capital_call_data(document)
            elif document.metadata.document_type == DocumentType.DISTRIBUTION_NOTICE:
                return await self._extract_distribution_data(document)
            elif document.metadata.document_type == DocumentType.VALUATION_REPORT:
                return await self._extract_valuation_data(document)
            elif document.metadata.document_type == DocumentType.QUARTERLY_UPDATE:
                return await self._extract_quarterly_update_data(document)
            else:
                logger.warning(f"No extraction method for document type: {document.metadata.document_type}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to extract fields: {e}")
            return None
    
    async def _extract_capital_call_data(self, document: Document) -> ExtractedData:
        """Extract data from Capital Call Notice."""
        prompt = """
Extract the following information from this Capital Call Notice document:

Required fields:
- fund_id: Fund identifier (string)
- call_date: Call date (ISO format: YYYY-MM-DD)
- lp_id: Limited Partner ID (string)
- call_amount: Call amount (number)
- currency: Currency code (string, e.g., USD, EUR)
- call_number: Call number (string)

Return the data as a JSON object with these exact field names. If a field is not found, use null.
Include a confidence score for each field (0.0 to 1.0).

Example format:
{
  "fund_id": "FUND-123",
  "call_date": "2024-01-15",
  "lp_id": "LP-456",
  "call_amount": 1000000.00,
  "currency": "USD",
  "call_number": "CC-001",
  "confidence_scores": {
    "fund_id": 0.95,
    "call_date": 0.90,
    "lp_id": 0.85,
    "call_amount": 0.95,
    "currency": 0.90,
    "call_number": 0.80
  }
}

Document content:
"""
        
        result = await self._call_openai(prompt + document.content[:4000])
        
        if result:
            try:
                data = json.loads(result)
                return ExtractedData(
                    capital_call=CapitalCallData(
                        fund_id=data.get("fund_id"),
                        call_date=data.get("call_date"),
                        lp_id=data.get("lp_id"),
                        call_amount=data.get("call_amount"),
                        currency=data.get("currency"),
                        call_number=data.get("call_number"),
                        confidence_scores=data.get("confidence_scores", {})
                    )
                )
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse capital call data: {e}")
        
        return ExtractedData()
    
    async def _extract_distribution_data(self, document: Document) -> ExtractedData:
        """Extract data from Distribution Notice."""
        prompt = """
Extract the following information from this Distribution Notice document:

Required fields:
- fund_id: Fund identifier (string)
- distribution_date: Distribution date (ISO format: YYYY-MM-DD)
- lp_id: Limited Partner ID (string)
- distribution_amount: Distribution amount (number)
- distribution_type: Type of distribution (string: ROC, CI, or other)
- currency: Currency code (string, e.g., USD, EUR)

Return the data as a JSON object with these exact field names. If a field is not found, use null.
Include a confidence score for each field (0.0 to 1.0).

Example format:
{
  "fund_id": "FUND-123",
  "distribution_date": "2024-01-15",
  "lp_id": "LP-456",
  "distribution_amount": 500000.00,
  "distribution_type": "ROC",
  "currency": "USD",
  "confidence_scores": {
    "fund_id": 0.95,
    "distribution_date": 0.90,
    "lp_id": 0.85,
    "distribution_amount": 0.95,
    "distribution_type": 0.90,
    "currency": 0.90
  }
}

Document content:
"""
        
        result = await self._call_openai(prompt + document.content[:4000])
        
        if result:
            try:
                data = json.loads(result)
                return ExtractedData(
                    distribution=DistributionData(
                        fund_id=data.get("fund_id"),
                        distribution_date=data.get("distribution_date"),
                        lp_id=data.get("lp_id"),
                        distribution_amount=data.get("distribution_amount"),
                        distribution_type=data.get("distribution_type"),
                        confidence_scores=data.get("confidence_scores", {})
                    )
                )
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse distribution data: {e}")
        
        return ExtractedData()
    
    async def _extract_valuation_data(self, document: Document) -> ExtractedData:
        """Extract data from Valuation Report."""
        prompt = """
Extract the following information from this Valuation Report document:

Required fields:
- valuation_date: Valuation date (ISO format: YYYY-MM-DD)
- methodology: Valuation methodology used (string)
- discount_rate: Discount rate used (number)
- multiples: Valuation multiples (object with multiple types)
- final_valuation: Final valuation amount (number)

Return the data as a JSON object with these exact field names. If a field is not found, use null.
Include a confidence score for each field (0.0 to 1.0).

Example format:
{
  "valuation_date": "2024-01-15",
  "methodology": "DCF",
  "discount_rate": 0.12,
  "multiples": {
    "revenue_multiple": 8.5,
    "ebitda_multiple": 12.0
  },
  "final_valuation": 50000000.00,
  "confidence_scores": {
    "valuation_date": 0.90,
    "methodology": 0.85,
    "discount_rate": 0.80,
    "multiples": 0.75,
    "final_valuation": 0.90
  }
}

Document content:
"""
        
        result = await self._call_openai(prompt + document.content[:4000])
        
        if result:
            try:
                data = json.loads(result)
                return ExtractedData(
                    valuation=ValuationData(
                        valuation_date=data.get("valuation_date"),
                        methodology=data.get("methodology"),
                        discount_rate=data.get("discount_rate"),
                        multiples=data.get("multiples"),
                        final_valuation=data.get("final_valuation"),
                        confidence_scores=data.get("confidence_scores", {})
                    )
                )
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse valuation data: {e}")
        
        return ExtractedData()
    
    async def _extract_quarterly_update_data(self, document: Document) -> ExtractedData:
        """Extract data from Quarterly Update."""
        prompt = """
Extract the following information from this Quarterly Update document:

Required fields:
- quarter: Quarter (string: Q1, Q2, Q3, Q4)
- year: Year (number)
- kpis: Key Performance Indicators (object with various metrics)
- narrative_highlights: Key narrative highlights (array of strings)

Return the data as a JSON object with these exact field names. If a field is not found, use null.
Include a confidence score for each field (0.0 to 1.0).

Example format:
{
  "quarter": "Q1",
  "year": 2024,
  "kpis": {
    "total_return": 0.15,
    "irr": 0.18,
    "dpi": 1.2
  },
  "narrative_highlights": [
    "Strong performance in technology investments",
    "Successful exit of portfolio company XYZ"
  ],
  "confidence_scores": {
    "quarter": 0.95,
    "year": 0.95,
    "kpis": 0.80,
    "narrative_highlights": 0.85
  }
}

Document content:
"""
        
        result = await self._call_openai(prompt + document.content[:4000])
        
        if result:
            try:
                data = json.loads(result)
                return ExtractedData(
                    quarterly_update=QuarterlyUpdateData(
                        quarter=data.get("quarter"),
                        year=data.get("year"),
                        kpis=data.get("kpis"),
                        narrative_highlights=data.get("narrative_highlights"),
                        confidence_scores=data.get("confidence_scores", {})
                    )
                )
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse quarterly update data: {e}")
        
        return ExtractedData()
    
    async def _call_openai(self, prompt: str) -> Optional[str]:
        """Call OpenAI API with the given prompt."""
        try:
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a financial data extraction specialist. Extract structured data from financial documents and return valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            return None


# Global extractor instance
field_extractor = FieldExtractor()
