"""Base SQLAlchemy mixins and timestamp helpers."""

from datetime import datetime, timezone
from app.extensions import db


def utc_now():
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Adds created_at and updated_at UTC columns to models."""

    created_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )
