"""
Export API Route — download invoice data as CSV or JSON.
GET /api/v1/export/csv
GET /api/v1/export/json
"""

import csv
import io
import json
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db, Collections
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()

CSV_FIELDS = [
    "id", "original_filename", "status",
    "invoice_number", "vendor_name", "vendor_tax_id",
    "buyer_name",
    "issued_date", "due_date",
    "currency", "subtotal", "tax", "discount", "total",
    "extraction_confidence",
    "uploaded_at", "processed_at",
]


def _flatten(doc: dict) -> dict:
    ed = doc.get("extracted_data") or {}
    return {
        "id":                   str(doc.get("_id", "")),
        "original_filename":    doc.get("original_filename", ""),
        "status":               doc.get("status", ""),
        "invoice_number":       ed.get("invoice_number", ""),
        "vendor_name":          (ed.get("vendor") or {}).get("name", ""),
        "vendor_tax_id":        (ed.get("vendor") or {}).get("tax_id", ""),
        "buyer_name":           (ed.get("buyer") or {}).get("name", ""),
        "issued_date":          (ed.get("dates") or {}).get("issued", ""),
        "due_date":             (ed.get("dates") or {}).get("due", ""),
        "currency":             (ed.get("amounts") or {}).get("currency", "IDR"),
        "subtotal":             (ed.get("amounts") or {}).get("subtotal", ""),
        "tax":                  (ed.get("amounts") or {}).get("tax", ""),
        "discount":             (ed.get("amounts") or {}).get("discount", ""),
        "total":                (ed.get("amounts") or {}).get("total", ""),
        "extraction_confidence": ed.get("extraction_confidence", ""),
        "uploaded_at":          str(doc.get("uploaded_at", "")),
        "processed_at":         str(doc.get("processed_at", "")),
    }


@router.get("/csv")
async def export_csv(
    status: str = Query(None, description="Filter by status"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Download all (or filtered) invoices as a UTF-8 CSV file."""
    query = {"status": status} if status else {}
    cursor = db[Collections.INVOICES].find(query).sort("uploaded_at", -1)
    docs = [doc async for doc in cursor]

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for doc in docs:
        writer.writerow(_flatten(doc))

    buf.seek(0)
    filename = f"invoices_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/json")
async def export_json(
    status: str = Query(None, description="Filter by status"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Download all (or filtered) invoices as a JSON file."""
    query = {"status": status} if status else {}
    cursor = db[Collections.INVOICES].find(query).sort("uploaded_at", -1)
    docs = [_flatten(doc) async for doc in cursor]

    content = json.dumps(docs, ensure_ascii=False, indent=2, default=str)
    filename = f"invoices_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    return StreamingResponse(
        iter([content]),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
