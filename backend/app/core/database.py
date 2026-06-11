"""
MongoDB connection using Motor (async driver).
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

_client: AsyncIOMotorClient = None
_db: AsyncIOMotorDatabase = None


async def connect_db():
    global _client, _db
    logger.info(f"Connecting to MongoDB: {settings.MONGODB_URL}")
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    _db = _client[settings.MONGODB_DB]
    # Ping to verify connection
    await _client.admin.command("ping")
    logger.info("✅ MongoDB connected successfully")


async def close_db():
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed")


def get_db() -> AsyncIOMotorDatabase:
    """Dependency injection — get DB instance in routes."""
    if _db is None:
        raise RuntimeError("Database not initialized. Call connect_db() first.")
    return _db


# Collection name constants
class Collections:
    INVOICES = "invoices"
    USERS = "users"
    PROCESSING_JOBS = "processing_jobs"
