from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    # MongoDB
    MONGO_URI: str = 'mongodb://localhost:27017'
    MONGO_DB: str = 'vegai'

    # Server
    APP_HOST: str = '0.0.0.0'
    APP_PORT: int = 8000
    BASE_URL: str = 'http://localhost:8000'

    # Uploads (local disk for MVP)
    UPLOAD_DIR: str = './data/uploads'
    MAX_UPLOAD_MB: int = 10

    # Risk thresholds
    RISK_LOW_MAX: int = 30
    RISK_MEDIUM_MAX: int = 70


settings = Settings()
