"""
Invoice Pydantic models — request, response, and database schemas.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VendorInfo(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class BuyerInfo(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None


class InvoiceDates(BaseModel):
    issued: Optional[str] = None
    due: Optional[str] = None


class LineItem(BaseModel):
    description: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    total: Optional[float] = None


class InvoiceAmounts(BaseModel):
    subtotal: Optional[float] = None
    tax_rate: Optional[float] = None
    tax: Optional[float] = None
    discount: Optional[float] = None
    total: Optional[float] = None
    currency: Optional[str] = "IDR"


class ExtractedData(BaseModel):
    invoice_number: Optional[str] = None
    vendor: VendorInfo = VendorInfo()
    buyer: BuyerInfo = BuyerInfo()
    dates: InvoiceDates = InvoiceDates()
    line_items: List[LineItem] = []
    amounts: InvoiceAmounts = InvoiceAmounts()
    extraction_confidence: float = 0.0
    raw_text: Optional[str] = None


# ── Database document schema ──────────────────────────────────────────────────

class InvoiceDocument(BaseModel):
    """Full invoice document as stored in MongoDB."""
    id: Optional[str] = Field(None, alias="_id")
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    gridfs_id: Optional[str] = None
    status: ProcessingStatus = ProcessingStatus.PENDING
    extracted_data: Optional[ExtractedData] = None
    error_message: Optional[str] = None
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None
    tags: List[str] = []
    notes: Optional[str] = None

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}


# ── API Response schemas ───────────────────────────────────────────────────────

class InvoiceResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    status: ProcessingStatus
    extracted_data: Optional[ExtractedData] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None


class InvoiceListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    invoices: List[InvoiceResponse]


class UploadResponse(BaseModel):
    message: str
    invoice_id: str
    status: ProcessingStatus
