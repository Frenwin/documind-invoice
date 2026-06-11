"""
Unit tests for OCR service — uses mocks so PaddleOCR is never invoked.
"""

import os
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path

from app.services.ocr.paddle_ocr import OCRService


@pytest.fixture
def ocr():
    return OCRService()


def _mock_ocr_result(lines):
    """Build the nested list structure PaddleOCR returns."""
    return [[[[None, (text, conf)]] for text, conf in lines]]


# ── Image extraction ──────────────────────────────────────────────────────────

def test_extract_from_image_returns_text_and_confidence(ocr, tmp_path):
    img_path = str(tmp_path / "test.png")
    # Create a tiny blank PNG so the path exists
    from PIL import Image as PILImage
    PILImage.new("RGB", (100, 50), "white").save(img_path)

    mock_result = _mock_ocr_result([
        ("Invoice No: INV-001", 0.95),
        ("Total: 1,000,000", 0.90),
    ])

    with patch("app.services.ocr.paddle_ocr.get_ocr_engine") as mock_engine:
        engine = MagicMock()
        engine.ocr.return_value = mock_result
        mock_engine.return_value = engine

        text, conf = ocr._extract_from_image(img_path)

    assert "INV-001" in text
    assert "1,000,000" in text
    assert 0 < conf <= 1.0


def test_extract_from_image_empty_result(ocr, tmp_path):
    img_path = str(tmp_path / "blank.png")
    from PIL import Image as PILImage
    PILImage.new("RGB", (10, 10), "white").save(img_path)

    with patch("app.services.ocr.paddle_ocr.get_ocr_engine") as mock_engine:
        engine = MagicMock()
        engine.ocr.return_value = [[]]
        mock_engine.return_value = engine

        text, conf = ocr._extract_from_image(img_path)

    assert text == ""
    assert conf == 0.0


# ── PDF extraction ────────────────────────────────────────────────────────────

def test_extract_from_pdf_concatenates_pages(ocr, tmp_path):
    pdf_path = str(tmp_path / "invoice.pdf")

    # We mock the entire PDF flow, so we just need a path string
    mock_page_text = "Page text content"
    mock_page_conf = 0.88

    with patch.object(ocr, "_extract_from_image", return_value=(mock_page_text, mock_page_conf)):
        with patch("app.services.ocr.paddle_ocr.fitz") as mock_fitz:
            mock_doc = MagicMock()
            mock_doc.__len__ = MagicMock(return_value=2)
            mock_doc.__iter__ = MagicMock(return_value=iter([MagicMock(), MagicMock()]))
            mock_fitz.open.return_value.__enter__ = MagicMock(return_value=mock_doc)
            mock_fitz.open.return_value = mock_doc
            mock_fitz.Matrix.return_value = MagicMock()

            page_mock = MagicMock()
            page_mock.get_pixmap.return_value.save = MagicMock()
            mock_doc.__iter__ = lambda self: iter([page_mock, page_mock])

            text, conf = ocr._extract_from_pdf(pdf_path)

    assert "Page 1" in text or mock_page_text in text


# ── File type routing ─────────────────────────────────────────────────────────

def test_unsupported_extension_raises(ocr):
    with pytest.raises(ValueError, match="Unsupported"):
        ocr.extract_text("/tmp/doc.docx")


# ── Preprocessor ─────────────────────────────────────────────────────────────

def test_preprocess_image_runs(tmp_path):
    from PIL import Image as PILImage
    from app.services.ocr.preprocessor import preprocess_image

    img_path = str(tmp_path / "sample.png")
    PILImage.new("RGB", (200, 100), "white").save(img_path)

    result = preprocess_image(img_path)
    assert result == img_path
    assert os.path.exists(result)
