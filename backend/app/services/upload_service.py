"""Secure file upload validation and storage service (local disk or PostgreSQL)."""

import os
import uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import StoredFile

# Magic-byte signatures for supported image types
_IMAGE_SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": ("png", "image/png"),
    b"\xff\xd8\xff": ("jpg", "image/jpeg"),
    b"GIF87a": ("gif", "image/gif"),
    b"GIF89a": ("gif", "image/gif"),
}


def _detect_image_type(header: bytes) -> tuple[str, str] | None:
    for sig, info in _IMAGE_SIGNATURES.items():
        if header.startswith(sig):
            return info
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return ("webp", "image/webp")
    return None


def save_uploaded_image(file_storage, subfolder: str = "evidence") -> str:
    """Validate an uploaded image by extension & magic bytes and store securely.

    Uses PostgreSQL StoredFile when FILE_STORAGE_MODE='database' (Vercel serverless)
    or local filesystem under UPLOAD_FOLDER otherwise.
    Returns the relative path (e.g., 'inspections/<uuid>.png').
    Raises ValueError on validation failure.
    """
    if not file_storage or not file_storage.filename:
        raise ValueError("No file provided")

    original = secure_filename(file_storage.filename)
    if "." not in original:
        raise ValueError("File must have a valid image extension")

    ext = original.rsplit(".", 1)[1].lower()
    allowed = current_app.config.get(
        "ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp", "gif"}
    )
    if ext not in allowed:
        raise ValueError(f"Unsupported file extension '.{ext}'. Allowed: {sorted(allowed)}")

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValueError("Uploaded file is empty")

    detected = _detect_image_type(raw_bytes[:16])
    if detected is None:
        raise ValueError("Uploaded file content is not a valid PNG, JPG, GIF, or WEBP image")

    _, mime_type = detected
    safe_subfolder = secure_filename(subfolder) or "general"
    filename = f"{uuid.uuid4().hex}.{ext}"
    rel_path = f"{safe_subfolder}/{filename}"

    storage_mode = current_app.config.get("FILE_STORAGE_MODE", "local")
    if storage_mode == "database":
        record = StoredFile(
            relative_path=rel_path,
            content_type=mime_type,
            data=raw_bytes,
            size_bytes=len(raw_bytes),
        )
        db.session.add(record)
        db.session.flush()
        return rel_path

    upload_root = Path(current_app.config["UPLOAD_FOLDER"])
    target_dir = (upload_root / safe_subfolder).resolve()
    if not str(target_dir).startswith(str(upload_root.resolve())):
        raise ValueError("Invalid upload subfolder")

    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / filename
    dest.write_bytes(raw_bytes)
    if os.path.getsize(dest) == 0:
        dest.unlink(missing_ok=True)
        raise ValueError("Uploaded file is empty")

    return rel_path
