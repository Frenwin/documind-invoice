"""
DocuMind Invoice — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import connect_db, close_db
from app.api.routes import invoices, upload, analytics, auth, export
from app.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("🚀 Starting DocuMind Invoice API...")
    await connect_db()
    yield
    logger.info("🛑 Shutting down DocuMind Invoice API...")
    await close_db()


app = FastAPI(
    title="DocuMind Invoice API",
    description="Intelligent Invoice Processing Platform — OCR + NLP + Analytics",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router,      prefix="/api/v1/auth",      tags=["Authentication"])
app.include_router(upload.router,    prefix="/api/v1/upload",    tags=["Upload & Processing"])
app.include_router(invoices.router,  prefix="/api/v1/invoices",  tags=["Invoices"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(export.router,    prefix="/api/v1/export",    tags=["Export"])


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "service": "DocuMind Invoice API", "version": "1.0.0"}
