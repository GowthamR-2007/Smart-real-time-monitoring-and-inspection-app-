"""Database-backed file storage model for serverless environments (e.g., Vercel)."""

from app.extensions import db
from app.models.base import TimestampMixin


class StoredFile(TimestampMixin, db.Model):
    __tablename__ = "stored_files"

    id = db.Column(db.Integer, primary_key=True)
    relative_path = db.Column(db.String(255), unique=True, nullable=False, index=True)
    content_type = db.Column(db.String(64), nullable=False)
    data = db.Column(db.LargeBinary, nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
