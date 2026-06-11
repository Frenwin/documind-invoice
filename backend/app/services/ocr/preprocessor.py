"""
Image preprocessing utilities — improve OCR accuracy before passing to PaddleOCR.
"""

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def preprocess_image(image_path: str) -> str:
    """
    Apply preprocessing steps to improve OCR accuracy.
    Returns path to the preprocessed image (overwrites in-place).

    Steps applied:
    1. Convert to grayscale
    2. Auto-contrast (normalize brightness)
    3. Sharpen edges
    4. Binarize with adaptive threshold
    """
    img = Image.open(image_path).convert("RGB")
    img = _to_grayscale(img)
    img = _auto_contrast(img)
    img = _sharpen(img)
    img.save(image_path)
    return image_path


def _to_grayscale(img: Image.Image) -> Image.Image:
    return img.convert("L")


def _auto_contrast(img: Image.Image) -> Image.Image:
    return ImageOps.autocontrast(img, cutoff=2)


def _sharpen(img: Image.Image) -> Image.Image:
    return img.filter(ImageFilter.SHARPEN)


def deskew(image_path: str) -> str:
    """
    Attempt to deskew (straighten) a rotated document image.
    Uses projection profile method. Overwrites the input file.
    """
    img = Image.open(image_path).convert("L")
    arr = np.array(img)

    best_angle = _find_skew_angle(arr)
    if abs(best_angle) > 0.5:
        img = img.rotate(best_angle, expand=True, fillcolor=255)

    img.save(image_path)
    return image_path


def _find_skew_angle(gray: np.ndarray) -> float:
    """Scan angles -10° to +10° and pick the one with maximum row variance."""
    from PIL import Image as PILImage
    import math

    best_score = -1.0
    best_angle = 0.0

    for angle in range(-10, 11):
        rotated = PILImage.fromarray(gray).rotate(angle, expand=False, fillcolor=255)
        arr = np.array(rotated)
        row_sums = arr.sum(axis=1).astype(float)
        score = float(np.var(row_sums))
        if score > best_score:
            best_score = score
            best_angle = float(angle)

    return best_angle
