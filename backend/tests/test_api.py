"""
API integration tests — uses httpx AsyncClient with MongoDB mocked via mongomock.
Requires: pip install mongomock-motor
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient, ASGITransport

from main import app
from app.core.database import get_db


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture
async def client():
    """httpx AsyncClient pointing at the FastAPI app in-process."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


# Minimal fake invoice doc returned by DB mocks
FAKE_INVOICE = {
    "_id": "test-uuid-1234",
    "filename": "test-uuid-1234.pdf",
    "original_filename": "invoice.pdf",
    "file_size": 1024,
    "file_type": "pdf",
    "status": "completed",
    "uploaded_at": "2024-01-15T10:00:00",
    "processed_at": "2024-01-15T10:00:05",
    "extracted_data": {
        "invoice_number": "INV-2024-001",
        "vendor": {"name": "PT. Test", "tax_id": None, "email": None, "phone": None, "address": None},
        "buyer": {"name": "PT. Buyer", "tax_id": None, "address": None},
        "dates": {"issued": "2024-01-15", "due": "2024-02-15"},
        "amounts": {"total": 10000000, "subtotal": 9000000, "tax": 1000000, "currency": "IDR"},
        "line_items": [],
        "extraction_confidence": 0.85,
        "raw_text": "sample text",
    },
    "tags": [],
}


# ── Health check ──────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


# ── Auth ──────────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_login_success(client):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.anyio
async def test_login_invalid_credentials(client):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "wrong"},
    )
    assert response.status_code == 401


# ── Invoices list ─────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_list_invoices_returns_paginated_response(client):
    fake_db = MagicMock()

    async def fake_count(query):
        return 1

    async def fake_to_list(n):
        return [dict(FAKE_INVOICE)]

    cursor_mock = MagicMock()
    cursor_mock.sort.return_value = cursor_mock
    cursor_mock.skip.return_value = cursor_mock
    cursor_mock.limit.return_value = cursor_mock
    cursor_mock.__aiter__ = AsyncMock(return_value=iter([dict(FAKE_INVOICE)]))

    fake_col = MagicMock()
    fake_col.count_documents = fake_count
    fake_col.find.return_value = cursor_mock
    fake_db.__getitem__ = MagicMock(return_value=fake_col)

    async def _fake_cursor_iter(self):
        yield dict(FAKE_INVOICE)

    cursor_mock.__aiter__ = _fake_cursor_iter

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        response = await client.get("/api/v1/invoices/")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "invoices" in data
    finally:
        app.dependency_overrides.clear()


# ── Invoice detail ────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_get_invoice_not_found(client):
    fake_db = MagicMock()
    fake_col = MagicMock()
    fake_col.find_one = AsyncMock(return_value=None)
    fake_db.__getitem__ = MagicMock(return_value=fake_col)

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        response = await client.get("/api/v1/invoices/nonexistent-id")
        assert response.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_get_invoice_success(client):
    fake_db = MagicMock()
    fake_col = MagicMock()
    fake_col.find_one = AsyncMock(return_value=dict(FAKE_INVOICE))
    fake_db.__getitem__ = MagicMock(return_value=fake_col)

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        response = await client.get("/api/v1/invoices/test-uuid-1234")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test-uuid-1234"
    finally:
        app.dependency_overrides.clear()


# ── Delete ────────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_delete_invoice_not_found(client):
    fake_db = MagicMock()
    fake_col = MagicMock()
    delete_result = MagicMock()
    delete_result.deleted_count = 0
    fake_col.delete_one = AsyncMock(return_value=delete_result)
    fake_db.__getitem__ = MagicMock(return_value=fake_col)

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        response = await client.delete("/api/v1/invoices/ghost-id")
        assert response.status_code == 404
    finally:
        app.dependency_overrides.clear()


# ── Analytics ─────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_analytics_summary_empty_db(client):
    fake_db = MagicMock()
    fake_col = MagicMock()

    async def fake_to_list(n):
        return []

    agg_cursor = MagicMock()
    agg_cursor.to_list = fake_to_list
    fake_col.aggregate.return_value = agg_cursor
    fake_db.__getitem__ = MagicMock(return_value=fake_col)

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        response = await client.get("/api/v1/analytics/summary")
        assert response.status_code == 200
        data = response.json()
        assert data["total_invoices"] == 0
    finally:
        app.dependency_overrides.clear()
