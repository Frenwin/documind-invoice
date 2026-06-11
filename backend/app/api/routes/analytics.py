"""
Analytics API Routes — aggregated data for dashboard
"""

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db, Collections
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/summary")
async def get_summary(db: AsyncIOMotorDatabase = Depends(get_db)):
    """
    Dashboard summary stats:
    total invoices, total amount, avg extraction confidence, status breakdown.
    """
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_invoices": {"$sum": 1},
                "total_amount": {"$sum": "$extracted_data.amounts.total"},
                "avg_confidence": {"$avg": "$extracted_data.extraction_confidence"},
                "completed": {
                    "$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}
                },
                "failed": {
                    "$sum": {"$cond": [{"$eq": ["$status", "failed"]}, 1, 0]}
                },
                "pending": {
                    "$sum": {"$cond": [{"$eq": ["$status", "pending"]}, 1, 0]}
                },
            }
        }
    ]
    result = await db[Collections.INVOICES].aggregate(pipeline).to_list(1)
    if not result:
        return {
            "total_invoices": 0,
            "total_amount": 0,
            "avg_confidence": 0,
            "completed": 0,
            "failed": 0,
            "pending": 0,
        }
    data = result[0]
    data.pop("_id", None)
    return data


@router.get("/trends")
async def get_monthly_trends(db: AsyncIOMotorDatabase = Depends(get_db)):
    """Monthly invoice count and total amount — for line/bar chart."""
    pipeline = [
        {"$match": {"status": "completed"}},
        {
            "$group": {
                "_id": {
                    "year": {"$year": "$uploaded_at"},
                    "month": {"$month": "$uploaded_at"},
                },
                "count": {"$sum": 1},
                "total_amount": {"$sum": "$extracted_data.amounts.total"},
            }
        },
        {"$sort": {"_id.year": 1, "_id.month": 1}},
        {
            "$project": {
                "_id": 0,
                "year": "$_id.year",
                "month": "$_id.month",
                "count": 1,
                "total_amount": 1,
            }
        },
    ]
    return await db[Collections.INVOICES].aggregate(pipeline).to_list(24)


@router.get("/vendors")
async def get_vendor_breakdown(db: AsyncIOMotorDatabase = Depends(get_db)):
    """Top vendors by total invoice amount — for pie/bar chart."""
    pipeline = [
        {"$match": {"status": "completed", "extracted_data.vendor.name": {"$ne": None}}},
        {
            "$group": {
                "_id": "$extracted_data.vendor.name",
                "count": {"$sum": 1},
                "total_amount": {"$sum": "$extracted_data.amounts.total"},
                "avg_amount": {"$avg": "$extracted_data.amounts.total"},
            }
        },
        {"$sort": {"total_amount": -1}},
        {"$limit": 10},
        {
            "$project": {
                "_id": 0,
                "vendor": "$_id",
                "count": 1,
                "total_amount": 1,
                "avg_amount": 1,
            }
        },
    ]
    return await db[Collections.INVOICES].aggregate(pipeline).to_list(10)


@router.get("/confidence-distribution")
async def get_confidence_distribution(db: AsyncIOMotorDatabase = Depends(get_db)):
    """Distribution of extraction confidence scores — for histogram."""
    pipeline = [
        {"$match": {"status": "completed"}},
        {
            "$bucket": {
                "groupBy": "$extracted_data.extraction_confidence",
                "boundaries": [0, 0.2, 0.4, 0.6, 0.8, 1.01],
                "default": "Other",
                "output": {"count": {"$sum": 1}},
            }
        },
    ]
    return await db[Collections.INVOICES].aggregate(pipeline).to_list(10)
