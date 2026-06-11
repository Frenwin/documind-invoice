"""
PaddleOCR Service — handles PDF and image OCR extraction.
"""

import os
import tempfile
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Lazy-loaded — only imported when first OCR call is made
_ocr_engine = None


def get_ocr_engine():
    global _ocr_engine
    if _ocr_engine is None:
        try:
            from paddleocr import PaddleOCR
        except (ImportError, RuntimeError, Exception) as e:
            raise RuntimeError(
                f"PaddleOCR failed to load ({e}). "
                "Fix numpy mismatch first: pip install 'numpy<2.0' "
                "then: pip install paddlepaddle==2.6.2 paddleocr==2.7.3"
            )
        logger.info("Initializing PaddleOCR engine...")
        _ocr_engine = PaddleOCR(
            use_angle_cls=True,
            lang=settings.PADDLE_OCR_LANG,
            use_gpu=settings.OCR_USE_GPU,
            show_log=False,
        )
        logger.info("✅ PaddleOCR initialized")
    return _ocr_engine


class OCRService:
    """Extracts text from PDF and image files using PaddleOCR."""

    def extract_text(self, file_path: str) -> Tuple[str, float]:
        """
        Main entry point. Detects file type and routes to appropriate extractor.

        Returns:
            Tuple[str, float]: (extracted_text, avg_confidence_score)
        """
        ext = Path(file_path).suffix.lower()
        if ext == ".pdf":
            return self._extract_from_pdf(file_path)
        elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
            return self._extract_from_image(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    def _extract_from_image(self, image_path: str) -> Tuple[str, float]:
        """Run OCR directly on an image file."""
        ocr = get_ocr_engine()
        result = ocr.ocr(image_path, cls=True)

        lines = []
        confidences = []

        if result and result[0]:
            for line in result[0]:
                text = line[1][0]
                confidence = line[1][1]
                lines.append(text)
                confidences.append(confidence)

        full_text = "\n".join(lines)
        avg_confidence = float(np.mean(confidences)) if confidences else 0.0

        logger.info(
            f"OCR complete — {len(lines)} lines, "
            f"avg confidence: {avg_confidence:.2%}"
        )
        return full_text, avg_confidence

    def _extract_from_pdf(self, pdf_path: str) -> Tuple[str, float]:
        """Convert PDF pages to images, then run OCR on each page."""
        import fitz  # PyMuPDF — lazy import
        doc = fitz.open(pdf_path)
        all_text = []
        all_confidences = []

        with tempfile.TemporaryDirectory() as tmp_dir:
            for page_num, page in enumerate(doc):
                # Render page to image at 300 DPI
                mat = fitz.Matrix(300 / 72, 300 / 72)
                pix = page.get_pixmap(matrix=mat)
                img_path = os.path.join(tmp_dir, f"page_{page_num}.png")
                pix.save(img_path)

                page_text, page_conf = self._extract_from_image(img_path)
                all_text.append(f"--- Page {page_num + 1} ---\n{page_text}")
                all_confidences.append(page_conf)

        doc.close()
        full_text = "\n\n".join(all_text)
        avg_confidence = float(np.mean(all_confidences)) if all_confidences else 0.0

        logger.info(
            f"PDF OCR complete — {len(doc)} pages, "
            f"avg confidence: {avg_confidence:.2%}"
        )
        return full_text, avg_confidence


# Singleton instance
ocr_service = OCRService()
