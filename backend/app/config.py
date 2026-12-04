"""Application configuration loaded from environment variables."""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

# Load .env from backend/ first, then project root if present
load_dotenv(BASE_DIR / ".env")
load_dotenv(ROOT_DIR / ".env")


def _parse_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _normalize_db_url(url: str | None) -> str | None:
    """Ensure postgres:// or postgresql:// URLs use psycopg2 driver for SQLAlchemy 2.x."""
    if not url:
        return url
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", os.urandom(32).hex())
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", os.urandom(32).hex())
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    JWT_TOKEN_LOCATION = ["headers", "query_string"]
    JWT_QUERY_STRING_NAME = "token"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    IS_VERCEL = _parse_bool(os.getenv("VERCEL"), default=False)
    FILE_STORAGE_MODE = os.getenv(
        "FILE_STORAGE_MODE", "database" if IS_VERCEL else "local"
    ).strip().lower()

    UPLOAD_FOLDER = (
        "/tmp/uploads"
        if IS_VERCEL
        else str((BASE_DIR / os.getenv("UPLOAD_FOLDER", "uploads")).resolve())
    )
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "10")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    ENABLE_SENSOR_SIMULATOR = _parse_bool(
        os.getenv("ENABLE_SENSOR_SIMULATOR"), default=True
    )
    SIMULATOR_INTERVAL_SECONDS = max(
        2, int(os.getenv("SIMULATOR_INTERVAL_SECONDS", "5"))
    )
    IOT_INGEST_API_KEY = os.getenv("IOT_INGEST_API_KEY", "")

    MQTT_ENABLED = _parse_bool(os.getenv("MQTT_ENABLED"), default=False)
    MQTT_BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
    MQTT_BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
    MQTT_TOPIC_PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "smartmonitor/sensors/#")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("DATABASE_URL"))


class TestingConfig(BaseConfig):
    TESTING = True
    ENABLE_SENSOR_SIMULATOR = False
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    )


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("DATABASE_URL"))


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
