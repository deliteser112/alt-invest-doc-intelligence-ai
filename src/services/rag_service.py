"""RAG (Retrieval-Augmented Generation) service for document intelligence."""

import logging
from typing import List, Optional, Dict, Any
from openai import OpenAI

from ..config import settings
from ..models import Document, DocumentQuery, DocumentSearchResult, DocumentType

logger = logging.getLogger(__name__)


class RAGService:
    """RAG service for intelligent document querying and generation."""
    
    def __init__(self, weaviate_service, field_extractor):
        """Initialize RAG service with dependencies."""
        self.weaviate_service = weaviate_service
        self.field_extractor = field_extractor
        self.openai_client = OpenAI(api_key=settings.openai_api_key)
    
    async def query_documents(self, query: DocumentQuery) -> List[DocumentSearchResult]:
        """Query documents using vector similarity search."""
        try:
            # Search for relevant documents
            search_results = await self.weaviate_service.search_documents(query)
            
            # Enhance results with additional context
            enhanced_results = []
            for result in search_results:
                enhanced_result = await self._enhance_search_result(result, query)
                enhanced_results.append(enhanced_result)
            
            logger.info(f"RAG query returned {len(enhanced_results)} results")
            return enhanced_results
            
        except Exception as e:
            logger.error(f"Failed to query documents: {e}")
            return []
    
    async def _enhance_search_result(self, result: DocumentSearchResult, query: DocumentQuery) -> DocumentSearchResult:
        """Enhance search result with additional context and analysis."""
        try:
            # Add matched fields analysis
            matched_fields = self._analyze_matched_fields(result.document, query.query_text)
            result.matched_fields = matched_fields
            
            # Add relevance explanation
            relevance_explanation = await self._generate_relevance_explanation(result, query)
            result.relevance_explanation = relevance_explanation
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to enhance search result: {e}")
            return result
    
    def _analyze_matched_fields(self, document: Document, query_text: str) -> List[str]:
        """Analyze which fields likely matched the query."""
        matched_fields = []
        query_lower = query_text.lower()
        
        # Check content
        if query_lower in document.content.lower():
            matched_fields.append("content")
        
        # Check extracted data
        if document.extracted_data:
            if document.extracted_data.capital_call:
                data = document.extracted_data.capital_call
                if self._check_field_match(data.fund_id, query_text):
                    matched_fields.append("fund_id")
                if self._check_field_match(data.lp_id, query_text):
                    matched_fields.append("lp_id")
                if self._check_field_match(str(data.call_amount), query_text):
                    matched_fields.append("call_amount")
                if self._check_field_match(data.currency, query_text):
                    matched_fields.append("currency")
            
            elif document.extracted_data.distribution:
                data = document.extracted_data.distribution
                if self._check_field_match(data.fund_id, query_text):
                    matched_fields.append("fund_id")
                if self._check_field_match(data.lp_id, query_text):
                    matched_fields.append("lp_id")
                if self._check_field_match(str(data.distribution_amount), query_text):
                    matched_fields.append("distribution_amount")
                if self._check_field_match(data.distribution_type, query_text):
                    matched_fields.append("distribution_type")
            
            elif document.extracted_data.valuation:
                data = document.extracted_data.valuation
                if self._check_field_match(data.methodology, query_text):
                    matched_fields.append("methodology")
                if self._check_field_match(str(data.final_valuation), query_text):
                    matched_fields.append("final_valuation")
        
        return matched_fields
    
    def _check_field_match(self, field_value: Optional[str], query_text: str) -> bool:
        """Check if a field value matches the query text."""
        if not field_value:
            return False
        return query_text.lower() in str(field_value).lower()
    
    async def _generate_relevance_explanation(self, result: DocumentSearchResult, query: DocumentQuery) -> str:
        """Generate an explanation of why the document is relevant to the query."""
        try:
            prompt = f"""
Explain why this document is relevant to the query: "{query.query_text}"

Document type: {result.document.metadata.document_type}
Document filename: {result.document.metadata.filename}
Similarity score: {result.similarity_score:.3f}
Matched fields: {', '.join(result.matched_fields)}

Document content preview (first 500 chars):
{result.document.content[:500]}...

Provide a brief explanation (1-2 sentences) of why this document is relevant to the query.
"""
            
            response = self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a financial document search assistant. Explain document relevance concisely."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=150
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Failed to generate relevance explanation: {e}")
            return "Document relevance could not be determined."
    
    async def generate_insights(self, query: DocumentQuery, search_results: List[DocumentSearchResult]) -> str:
        """Generate insights based on search results."""
        try:
            if not search_results:
                return "No relevant documents found for the query."
            
            # Prepare context from search results
            context = self._prepare_context_for_insights(search_results)
            
            prompt = f"""
Based on the following financial documents, provide insights for the query: "{query.query_text}"

Context from {len(search_results)} relevant documents:

{context}

Please provide:
1. Key findings and patterns
2. Quantitative insights (if applicable)
3. Recommendations or next steps
4. Any important caveats or limitations

Keep the response concise but comprehensive.
"""
            
            response = self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a financial analyst providing insights from document analysis."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4,
                max_tokens=800
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Failed to generate insights: {e}")
            return "Unable to generate insights at this time."
    
    def _prepare_context_for_insights(self, search_results: List[DocumentSearchResult]) -> str:
        """Prepare context from search results for insight generation."""
        context_parts = []
        
        for i, result in enumerate(search_results[:5]):  # Limit to top 5 results
            doc = result.document
            context_part = f"""
Document {i+1}:
- Type: {doc.metadata.document_type}
- Filename: {doc.metadata.filename}
- Similarity: {result.similarity_score:.3f}
- Matched fields: {', '.join(result.matched_fields)}
"""
            
            # Add extracted data if available
            if doc.extracted_data:
                if doc.extracted_data.capital_call:
                    data = doc.extracted_data.capital_call
                    context_part += f"- Fund ID: {data.fund_id}\n"
                    context_part += f"- Call Amount: {data.call_amount} {data.currency}\n"
                    context_part += f"- Call Date: {data.call_date}\n"
                
                elif doc.extracted_data.distribution:
                    data = doc.extracted_data.distribution
                    context_part += f"- Fund ID: {data.fund_id}\n"
                    context_part += f"- Distribution Amount: {data.distribution_amount}\n"
                    context_part += f"- Distribution Type: {data.distribution_type}\n"
                
                elif doc.extracted_data.valuation:
                    data = doc.extracted_data.valuation
                    context_part += f"- Valuation Date: {data.valuation_date}\n"
                    context_part += f"- Methodology: {data.methodology}\n"
                    context_part += f"- Final Valuation: {data.final_valuation}\n"
            
            context_parts.append(context_part)
        
        return "\n".join(context_parts)
    
    async def get_document_summary(self, document: Document) -> str:
        """Generate a summary of a specific document."""
        try:
            prompt = f"""
Provide a concise summary of this financial document:

Document type: {document.metadata.document_type}
Filename: {document.metadata.filename}

Content:
{document.content[:2000]}...

Please provide:
1. Document purpose and key information
2. Important dates, amounts, and identifiers
3. Key findings or highlights
4. Any notable patterns or trends

Keep the summary under 200 words.
"""
            
            response = self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a financial document analyst. Provide clear, concise summaries."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Failed to generate document summary: {e}")
            return "Unable to generate summary at this time."
    
    async def get_collection_analytics(self) -> Dict[str, Any]:
        """Get analytics about the document collection."""
        try:
            # Get basic stats from Weaviate
            stats = await self.weaviate_service.get_collection_stats()
            
            # Add additional analytics
            analytics = {
                "total_documents": stats.get("total_documents", 0),
                "document_types": stats.get("document_types", {}),
                "collection_health": "healthy" if stats.get("total_documents", 0) > 0 else "empty"
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get collection analytics: {e}")
            return {"error": "Unable to retrieve analytics"}


# Global RAG service instance (will be initialized in main)
rag_service = None
