"""
MongoDB service layer — CRUD helpers used by API routes.
Wraps Motor async operations so routes stay thin.
"""

from datetime import datetime
from typing import Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import Collections
from app.utils.logger import get_logger

logger = get_logger(__name__)


class InvoiceStore:
    """Async CRUD operations for the invoices collection."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self._col = db[Collections.INVOICES]

    async def insert(self, doc: dict) -> str:
        await self._col.insert_one(doc)
        return doc["_id"]

    async def get_by_id(self, invoice_id: str) -> Optional[dict]:
        return await self._col.find_one({"_id": invoice_id})

    async def list(
        self,
        query: dict = None,
        skip: int = 0,
        limit: int = 20,
        sort_field: str = "uploaded_at",
        sort_dir: int = -1,
    ) -> List[dict]:
        cursor = (
            self._col.find(query or {})
            .sort(sort_field, sort_dir)
            .skip(skip)
            .limit(limit)
        )
        return [doc async for doc in cursor]

    async def count(self, query: dict = None) -> int:
        return await self._col.count_documents(query or {})

    async def update(self, invoice_id: str, update: dict) -> bool:
        result = await self._col.update_one({"_id": invoice_id}, {"$set": update})
        return result.matched_count > 0

    async def delete(self, invoice_id: str) -> bool:
        result = await self._col.delete_one({"_id": invoice_id})
        return result.deleted_count > 0

    async def set_status(self, invoice_id: str, status: str, **extra) -> None:
        payload = {"status": status, **extra}
        await self._col.update_one({"_id": invoice_id}, {"$set": payload})

    async def set_processing_result(
        self,
        invoice_id: str,
        extracted_data: dict,
        gridfs_id: Optional[str] = None,
    ) -> None:
        update = {
            "status": "completed",
            "extracted_data": extracted_data,
            "processed_at": datetime.utcnow(),
        }
        if gridfs_id:
            update["gridfs_id"] = gridfs_id
        await self._col.update_one({"_id": invoice_id}, {"$set": update})

    async def ensure_indexes(self) -> None:
        """Create recommended indexes (idempotent — safe to call on startup)."""
        await self._col.create_index([("uploaded_at", -1)])
        await self._col.create_index([("status", 1)])
        await self._col.create_index([("extracted_data.vendor.name", 1)])
        await self._col.create_index([("extracted_data.amounts.total", 1)])
        logger.info("Invoice collection indexes ensured")
