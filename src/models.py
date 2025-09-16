"""Data models for the Alternative Investments Document Intelligence platform."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, field_validator
from uuid import UUID, uuid4


class DocumentType(str, Enum):
    """Supported document types."""
    CAPITAL_CALL_NOTICE = "capital_call_notice"
    DISTRIBUTION_NOTICE = "distribution_notice"
    VALUATION_REPORT = "valuation_report"
    QUARTERLY_UPDATE = "quarterly_update"
    UNKNOWN = "unknown"


class ProcessingStatus(str, Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    """Document metadata."""
    document_id: UUID = Field(default_factory=uuid4)
    filename: str
    file_size: int
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    document_type: Optional[DocumentType] = None
    classification_confidence: Optional[float] = None
    processing_errors: List[str] = Field(default_factory=list)


class CapitalCallData(BaseModel):
    """Extracted data from Capital Call Notice."""
    fund_id: Optional[str] = Field(None, description="Fund identifier")
    call_date: Optional[datetime] = Field(None, description="Call date")
    lp_id: Optional[str] = Field(None, description="Limited Partner ID")
    call_amount: Optional[float] = Field(None, description="Call amount", ge=0)
    currency: Optional[str] = Field(None, description="Currency code (e.g., USD, EUR)")
    call_number: Optional[str] = Field(None, description="Call number")
    confidence_scores: Dict[str, float] = Field(default_factory=dict, description="Confidence scores for each field")
    
    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v):
        if v and len(v) != 3:
            raise ValueError('Currency must be a 3-letter code')
        return v


class DistributionData(BaseModel):
    """Extracted data from Distribution Notice."""
    fund_id: Optional[str] = None
    distribution_date: Optional[datetime] = None
    lp_id: Optional[str] = None
    distribution_amount: Optional[float] = None
    distribution_type: Optional[str] = None  # ROC, CI, etc.
    confidence_scores: Dict[str, float] = Field(default_factory=dict)


class ValuationData(BaseModel):
    """Extracted data from Valuation Report."""
    valuation_date: Optional[datetime] = None
    methodology: Optional[str] = None
    discount_rate: Optional[float] = None
    multiples: Optional[Dict[str, float]] = None
    final_valuation: Optional[float] = None
    confidence_scores: Dict[str, float] = Field(default_factory=dict)


class QuarterlyUpdateData(BaseModel):
    """Extracted data from Quarterly Update."""
    quarter: Optional[str] = None
    year: Optional[int] = None
    kpis: Optional[Dict[str, Any]] = None
    narrative_highlights: Optional[List[str]] = None
    confidence_scores: Dict[str, float] = Field(default_factory=dict)


class ExtractedData(BaseModel):
    """Container for all extracted data types."""
    capital_call: Optional[CapitalCallData] = None
    distribution: Optional[DistributionData] = None
    valuation: Optional[ValuationData] = None
    quarterly_update: Optional[QuarterlyUpdateData] = None


class Document(BaseModel):
    """Complete document model."""
    metadata: DocumentMetadata
    content: str
    extracted_data: Optional[ExtractedData] = None
    vector_id: Optional[str] = None  # Weaviate vector ID


class DocumentQuery(BaseModel):
    """Query model for document search."""
    query_text: str
    document_types: Optional[List[DocumentType]] = None
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    limit: int = Field(default=10, ge=1, le=100)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)


class DocumentSearchResult(BaseModel):
    """Search result model."""
    document: Document
    similarity_score: float
    matched_fields: List[str] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    """Response model for document upload."""
    document_id: UUID
    status: ProcessingStatus
    message: str


class DocumentProcessingStatus(BaseModel):
    """Document processing status response."""
    document_id: UUID
    status: ProcessingStatus
    progress_percentage: float
    current_step: Optional[str] = None
    errors: List[str] = Field(default_factory=list)


class HealthCheck(BaseModel):
    """Health check response."""
    status: str
    timestamp: datetime
    version: str
    services: Dict[str, str] = Field(default_factory=dict)
