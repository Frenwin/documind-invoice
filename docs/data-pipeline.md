# Data Pipeline — DocuMind Invoice

## Overview

DocuMind processes invoices through a 4-stage pipeline:

```
[File Upload] → [OCR] → [NLP Extraction] → [MongoDB Storage]
```

---

## Stage 1: File Upload & Validation

**Entry point:** `POST /api/v1/upload`

1. File type validation (PDF, PNG, JPG, TIFF)
2. File size check (max 20 MB)
3. Save to temp directory `/tmp/documind_uploads/`
4. Create MongoDB document with `status: pending`
5. Return `invoice_id` immediately — processing is async

---

## Stage 2: OCR (PaddleOCR)

**Module:** `backend/app/services/ocr/paddle_ocr.py`

### PDF Files
1. PyMuPDF renders each page to PNG at 300 DPI
2. Each page image passed to PaddleOCR
3. Results concatenated with page separators

### Image Files
1. Image passed directly to PaddleOCR
2. Uses angle classification (`use_angle_cls=True`) to handle rotated text

### Output
- `raw_text: str` — full extracted text
- `ocr_confidence: float` — average confidence across all lines

### Accuracy Tips
- Use 300 DPI or higher for PDF rendering
- Ensure good contrast in invoice images
- PaddleOCR supports both printed and handwritten text

---

## Stage 3: NLP Extraction

**Module:** `backend/app/services/nlp/extractor.py`

### Pipeline Steps

```
raw_text
  → normalize (whitespace, newlines)
  → regex extraction (invoice number, dates, amounts, tax IDs)
  → spaCy NER (organization names as fallback)
  → line item table parsing
  → confidence scoring
```

### Field Extraction Strategy

| Field | Primary Method | Fallback |
|---|---|---|
| Invoice number | Regex (INV-*, No. *) | — |
| Vendor name | Regex (PT., CV., "From:") | spaCy ORG entity |
| Buyer name | Regex ("To:", "Bill To:") | — |
| Invoice date | Regex (Date:, Tanggal:) | — |
| Total amount | Regex (Grand Total, TOTAL) | — |
| Tax | Regex (PPN, VAT, Tax) | — |
| Email | Standard email regex | — |
| Phone | Phone number pattern | — |

### Confidence Scoring

```
confidence = 0.7 × field_score + 0.3 × ocr_confidence

field_score weights:
  invoice_number: 20%
  vendor_name:    15%
  total_amount:   20%
  issued_date:    15%
  line_items:     15%
  tax_amount:      5%
  buyer_name:     10%
```

---

## Stage 4: MongoDB Storage

**Module:** `backend/app/services/storage/mongo_client.py`

### Document Schema

```
Collection: invoices
{
  _id: UUID string,
  filename: string,
  original_filename: string,
  file_size: int,
  file_type: string,
  status: "pending" | "processing" | "completed" | "failed",
  extracted_data: ExtractedData,
  error_message: string | null,
  uploaded_at: ISODate,
  processed_at: ISODate | null,
  tags: string[]
}
```

### Indexes (recommended)

```javascript
db.invoices.createIndex({ "uploaded_at": -1 })
db.invoices.createIndex({ "status": 1 })
db.invoices.createIndex({ "extracted_data.vendor.name": 1 })
db.invoices.createIndex({ "extracted_data.amounts.total": 1 })
```

---

## Error Handling

If any stage fails:
1. Status set to `failed`
2. `error_message` populated with exception message
3. Temp file cleaned up
4. No data loss — document remains in MongoDB with failed status
