"""
Application configuration — loads from environment variables.
"""

import tempfile
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import List

_DEFAULT_UPLOAD_DIR = str(Path(tempfile.gettempdir()) / "documind_uploads")


class Settings(BaseSettings):
    # App
    APP_NAME: str = "DocuMind Invoice"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # API
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "documind"

    # JWT Auth
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # File Upload
    MAX_FILE_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "png", "jpg", "jpeg", "tiff"]
    UPLOAD_DIR: str = _DEFAULT_UPLOAD_DIR

    # OCR
    PADDLE_OCR_LANG: str = "en"
    OCR_USE_GPU: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
