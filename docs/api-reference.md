# API Reference — DocuMind Invoice

Base URL: `http://localhost:8000/api/v1`

Interactive docs: `http://localhost:8000/docs` (Swagger UI)

---

## Authentication

All endpoints (except `/auth/login` and `/health`) require a Bearer token.

```
Authorization: Bearer <access_token>
```

### POST /auth/login

Get access token.

**Request**
```
Content-Type: application/x-www-form-urlencoded

username=admin&password=admin123
```

**Response**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

---

## Upload & Processing

### POST /upload

Upload an invoice file. Processing runs asynchronously in the background.

**Request** — `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | file | ✅ | PDF, PNG, JPG, or TIFF (max 20MB) |

**Response** `202 Accepted`
```json
{
  "message": "Invoice uploaded successfully. Processing started.",
  "invoice_id": "3f7a2b1c-...",
  "status": "pending"
}
```

**Errors**
- `400` — Unsupported file type
- `413` — File too large

---

## Invoices

### GET /invoices

List all invoices with pagination.

**Query Parameters**

| Param | Type | Default | Description |
|---|---|---|---|
| `page` | int | 1 | Page number |
| `page_size` | int | 20 | Items per page (max 100) |
| `status` | string | — | Filter: `pending`, `processing`, `completed`, `failed` |

**Response**
```json
{
  "total": 47,
  "page": 1,
  "page_size": 20,
  "invoices": [
    {
      "id": "3f7a2b1c-...",
      "filename": "3f7a2b1c-....pdf",
      "original_filename": "invoice-jan-2024.pdf",
      "status": "completed",
      "extracted_data": { ... },
      "uploaded_at": "2024-01-15T10:30:00",
      "processed_at": "2024-01-15T10:30:12"
    }
  ]
}
```

### GET /invoices/{id}

Get a single invoice by ID.

**Response** — Single `InvoiceResponse` object

### DELETE /invoices/{id}

Delete an invoice. Returns `204 No Content`.

### PATCH /invoices/{id}/tags

Update tags on an invoice.

**Request Body** — JSON array of strings
```json
["fintech", "q1-2024", "approved"]
```

---

## Analytics

### GET /analytics/summary

Dashboard summary statistics.

**Response**
```json
{
  "total_invoices": 47,
  "total_amount": 892500000,
  "avg_confidence": 0.87,
  "completed": 42,
  "failed": 3,
  "pending": 2
}
```

### GET /analytics/trends

Monthly invoice count and total amount (last 24 months).

**Response**
```json
[
  { "year": 2024, "month": 1, "count": 12, "total_amount": 187500000 },
  { "year": 2024, "month": 2, "count": 8,  "total_amount": 134200000 }
]
```

### GET /analytics/vendors

Top 10 vendors by total invoice amount.

**Response**
```json
[
  {
    "vendor": "PT. Maju Bersama",
    "count": 8,
    "total_amount": 345000000,
    "avg_amount": 43125000
  }
]
```

### GET /analytics/confidence-distribution

Extraction confidence score distribution (histogram buckets).

**Response**
```json
[
  { "_id": 0.8, "count": 31 },
  { "_id": 0.6, "count": 8  },
  { "_id": 0.4, "count": 3  }
]
```

---

## Extracted Data Schema

```json
{
  "invoice_number": "INV-2024-001",
  "vendor": {
    "name": "PT. Maju Bersama",
    "address": "Jl. Sudirman No. 123, Jakarta",
    "tax_id": "01.234.567.8-901.000",
    "email": "info@majubersama.co.id",
    "phone": "+62 21 1234567"
  },
  "buyer": {
    "name": "PT. Teknologi Nusantara",
    "address": "Jl. Gatot Subroto No. 45, Jakarta",
    "tax_id": null
  },
  "dates": {
    "issued": "2024-01-15",
    "due": "2024-02-15"
  },
  "line_items": [
    {
      "description": "Software Development Service",
      "quantity": 1,
      "unit": null,
      "unit_price": 15000000,
      "total": 15000000
    }
  ],
  "amounts": {
    "subtotal": 15000000,
    "tax_rate": null,
    "tax": 1650000,
    "discount": null,
    "total": 16650000,
    "currency": "IDR"
  },
  "extraction_confidence": 0.91,
  "raw_text": "..."
}
```
