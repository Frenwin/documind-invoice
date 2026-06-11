"""
Invoices API Routes — CRUD operations
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db, Collections
from app.models.invoice import InvoiceResponse, InvoiceListResponse
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


def _serialize(doc: dict) -> dict:
    """Convert MongoDB _id to string id."""
    if doc and "_id" in doc:
        doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("/", response_model=InvoiceListResponse)
async def list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """List all invoices with pagination and optional status filter."""
    query = {}
    if status:
        query["status"] = status

    total = await db[Collections.INVOICES].count_documents(query)
    skip = (page - 1) * page_size

    cursor = (
        db[Collections.INVOICES]
        .find(query)
        .sort("uploaded_at", -1)
        .skip(skip)
        .limit(page_size)
    )
    docs = [_serialize(doc) async for doc in cursor]

    return InvoiceListResponse(
        total=total,
        page=page,
        page_size=page_size,
        invoices=docs,
    )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Get a single invoice by ID."""
    doc = await db[Collections.INVOICES].find_one({"_id": invoice_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return _serialize(doc)


@router.delete("/{invoice_id}", status_code=204)
async def delete_invoice(
    invoice_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Delete an invoice."""
    result = await db[Collections.INVOICES].delete_one({"_id": invoice_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Invoice not found")


@router.patch("/{invoice_id}/tags")
async def update_tags(
    invoice_id: str,
    tags: list[str],
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Update tags on an invoice."""
    result = await db[Collections.INVOICES].update_one(
        {"_id": invoice_id},
        {"$set": {"tags": tags}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return {"message": "Tags updated", "tags": tags}
