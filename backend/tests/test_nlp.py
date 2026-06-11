"""
Unit tests for the NLP invoice extractor.
"""

import pytest
from app.services.nlp.extractor import InvoiceExtractor


@pytest.fixture
def extractor():
    return InvoiceExtractor()


SAMPLE_INVOICE_TEXT = """
PT. Maju Bersama
Jl. Sudirman No. 123, Jakarta Pusat
NPWP: 01.234.567.8-901.000
Email: info@majubersama.co.id

INVOICE

Invoice No: INV-2024-001
Date: 15/01/2024
Due Date: 14/02/2024

Bill To:
PT. Teknologi Nusantara
Jl. Gatot Subroto No. 45, Jakarta Selatan

Description                        Qty   Unit Price      Total
Software Development Service         1   15,000,000   15,000,000
UI/UX Design Consultation            2    2,500,000    5,000,000

Subtotal:    20,000,000
PPN (11%):    2,200,000
Grand Total: 22,200,000 IDR
"""


def test_extract_invoice_number(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.invoice_number == "INV-2024-001"


def test_extract_vendor_name(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.vendor.name is not None
    assert "Maju Bersama" in result.vendor.name


def test_extract_dates(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.dates.issued == "2024-01-15"
    assert result.dates.due == "2024-02-14"


def test_extract_total_amount(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.amounts.total is not None
    assert result.amounts.total > 0


def test_extract_currency(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.amounts.currency == "IDR"


def test_extract_tax_id(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.vendor.tax_id is not None


def test_extract_email(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT)
    assert result.vendor.email == "info@majubersama.co.id"


def test_confidence_score(extractor):
    result = extractor.extract(SAMPLE_INVOICE_TEXT, ocr_confidence=0.95)
    assert 0 <= result.extraction_confidence <= 1


def test_empty_text(extractor):
    result = extractor.extract("")
    assert result.invoice_number is None
    assert result.amounts.total is None
    assert result.extraction_confidence == 0.0
