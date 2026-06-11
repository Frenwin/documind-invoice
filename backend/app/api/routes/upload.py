"""
Upload & Processing API Route
POST /api/v1/upload — upload invoice file and trigger OCR + NLP pipeline
"""

import os
import uuid
import asyncio
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, BackgroundTasks
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db, Collections
from app.models.invoice import UploadResponse, ProcessingStatus, InvoiceDocument
from app.services.ocr.paddle_ocr import ocr_service
from app.services.nlp.extractor import invoice_extractor
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


async def process_invoice(invoice_id: str, file_path: str, db: AsyncIOMotorDatabase):
    """
    Background task: runs OCR → NLP → saves extracted data to MongoDB.
    """
    try:
        logger.info(f"Processing invoice {invoice_id}...")

        # Update status to PROCESSING
        await db[Collections.INVOICES].update_one(
            {"_id": invoice_id},
            {"$set": {"status": ProcessingStatus.PROCESSING}},
        )

        # Step 1: OCR
        raw_text, ocr_confidence = ocr_service.extract_text(file_path)

        # Step 2: NLP extraction
        extracted = invoice_extractor.extract(raw_text, ocr_confidence)

        # Step 3: Save results
        await db[Collections.INVOICES].update_one(
            {"_id": invoice_id},
            {
                "$set": {
                    "status": ProcessingStatus.COMPLETED,
                    "extracted_data": extracted.model_dump(),
                    "processed_at": datetime.utcnow(),
                }
            },
        )
        logger.info(f"✅ Invoice {invoice_id} processed successfully")

    except Exception as e:
        logger.error(f"❌ Failed to process invoice {invoice_id}: {e}")
        await db[Collections.INVOICES].update_one(
            {"_id": invoice_id},
            {
                "$set": {
                    "status": ProcessingStatus.FAILED,
                    "error_message": str(e),
                }
            },
        )
    finally:
        # Clean up temp file
        if os.path.exists(file_path):
            os.remove(file_path)


@router.post("/", response_model=UploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_invoice(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    Upload an invoice file (PDF, PNG, JPG, TIFF).
    Processing runs in the background — poll GET /invoices/{id} for results.
    """
    # Validate file extension
    ext = Path(file.filename).suffix.lower().lstrip(".")
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {settings.ALLOWED_EXTENSIONS}",
        )

    # Validate file size
    content = await file.read()
    file_size_mb = len(content) / (1024 * 1024)
    if file_size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({file_size_mb:.1f}MB). Max: {settings.MAX_FILE_SIZE_MB}MB",
        )

    # Save to temp storage
    invoice_id = str(uuid.uuid4())
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(settings.UPLOAD_DIR, f"{invoice_id}.{ext}")
    with open(file_path, "wb") as f:
        f.write(content)

    # Create invoice document in MongoDB
    invoice_doc = {
        "_id": invoice_id,
        "filename": f"{invoice_id}.{ext}",
        "original_filename": file.filename,
        "file_size": len(content),
        "file_type": ext,
        "status": ProcessingStatus.PENDING,
        "uploaded_at": datetime.utcnow(),
    }
    await db[Collections.INVOICES].insert_one(invoice_doc)

    # Trigger background processing
    background_tasks.add_task(process_invoice, invoice_id, file_path, db)

    logger.info(f"Invoice {invoice_id} queued for processing: {file.filename}")

    return UploadResponse(
        message="Invoice uploaded successfully. Processing started.",
        invoice_id=invoice_id,
        status=ProcessingStatus.PENDING,
    )
