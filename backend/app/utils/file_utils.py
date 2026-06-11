"""
File handling utilities — validation, temp-file management, MIME detection.
"""

import os
import hashlib
from pathlib import Path
from typing import Tuple

from app.core.config import settings


MIME_MAP = {
    "pdf":  "application/pdf",
    "png":  "image/png",
    "jpg":  "image/jpeg",
    "jpeg": "image/jpeg",
    "tiff": "image/tiff",
    "tif":  "image/tiff",
}


def validate_extension(filename: str) -> str:
    """
    Return the lowercase extension (without dot) if allowed, else raise ValueError.
    """
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Allowed: {settings.ALLOWED_EXTENSIONS}"
        )
    return ext


def validate_size(content: bytes) -> float:
    """
    Return file size in MB. Raises ValueError if it exceeds the configured limit.
    """
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        raise ValueError(
            f"File too large ({size_mb:.1f} MB). "
            f"Max allowed: {settings.MAX_FILE_SIZE_MB} MB"
        )
    return size_mb


def save_temp_file(content: bytes, invoice_id: str, ext: str) -> str:
    """Write bytes to a temp file and return its path."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    path = os.path.join(settings.UPLOAD_DIR, f"{invoice_id}.{ext}")
    with open(path, "wb") as f:
        f.write(content)
    return path


def delete_temp_file(path: str) -> None:
    """Delete a temp file silently (no error if it doesn't exist)."""
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def compute_md5(content: bytes) -> str:
    return hashlib.md5(content).hexdigest()


def get_mime_type(ext: str) -> str:
    return MIME_MAP.get(ext.lower(), "application/octet-stream")


def human_readable_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 ** 2):.1f} MB"
