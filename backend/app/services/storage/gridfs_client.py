"""
GridFS service — stores and retrieves raw invoice files in MongoDB GridFS.
Uses motor's AsyncIOMotorGridFSBucket for async I/O.
"""

import os
from typing import Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorGridFSBucket

from app.utils.logger import get_logger

logger = get_logger(__name__)


class GridFSClient:
    """Thin async wrapper around Motor's GridFSBucket."""

    def __init__(self, db: AsyncIOMotorDatabase, bucket_name: str = "invoices"):
        self._bucket = AsyncIOMotorGridFSBucket(db, bucket_name=bucket_name)

    async def upload_file(
        self,
        file_path: str,
        filename: str,
        metadata: Optional[dict] = None,
    ) -> str:
        """
        Upload a file from disk to GridFS.
        Returns the GridFS file ID as a string.
        """
        with open(file_path, "rb") as f:
            file_id = await self._bucket.upload_from_stream(
                filename,
                f,
                metadata=metadata or {},
            )
        logger.info(f"Uploaded {filename} to GridFS → {file_id}")
        return str(file_id)

    async def download_file(self, file_id: str, dest_path: str) -> str:
        """
        Download a GridFS file to dest_path on disk.
        Returns dest_path.
        """
        from bson import ObjectId

        with open(dest_path, "wb") as f:
            await self._bucket.download_to_stream(ObjectId(file_id), f)
        logger.info(f"Downloaded GridFS {file_id} → {dest_path}")
        return dest_path

    async def read_bytes(self, file_id: str) -> bytes:
        """Return raw bytes of a GridFS file (small files only)."""
        from bson import ObjectId
        import io

        buf = io.BytesIO()
        await self._bucket.download_to_stream(ObjectId(file_id), buf)
        return buf.getvalue()

    async def delete_file(self, file_id: str) -> None:
        """Delete a file from GridFS."""
        from bson import ObjectId

        await self._bucket.delete(ObjectId(file_id))
        logger.info(f"Deleted GridFS file {file_id}")

    async def file_exists(self, file_id: str) -> bool:
        """Check whether a GridFS file exists."""
        from bson import ObjectId

        cursor = self._bucket.find({"_id": ObjectId(file_id)})
        docs = await cursor.to_list(1)
        return len(docs) > 0
