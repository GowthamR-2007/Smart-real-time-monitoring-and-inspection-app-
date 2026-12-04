"""Secure file upload validation and storage service."""

import os
import uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename

# Magic-byte signatures for supported image types
_IMAGE_SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": "png",
    b"\xff\xd8\xff": "jpg",
    b"GIF87a": "gif",
    b"GIF89a": "gif",
}


def _detect_image_type(header: bytes) -> str | None:
    for sig, ext in _IMAGE_SIGNATURES.items():
        if header.startswith(sig):
            return ext
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    return None


def save_uploaded_image(file_storage, subfolder: str = "evidence") -> str:
    """Validate an uploaded image by extension & magic bytes and store with UUID filename.

    Returns the relative path under uploads/ (e.g., 'evidence/<uuid>.png').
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

    stream = file_storage.stream
    pos = stream.tell()
    header = stream.read(16)
    stream.seek(pos)

    detected = _detect_image_type(header)
    if detected is None:
        raise ValueError("Uploaded file content is not a valid PNG, JPG, GIF, or WEBP image")

    safe_subfolder = secure_filename(subfolder) or "general"
    upload_root = Path(current_app.config["UPLOAD_FOLDER"])
    target_dir = (upload_root / safe_subfolder).resolve()
    if not str(target_dir).startswith(str(upload_root.resolve())):
        raise ValueError("Invalid upload subfolder")

    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{ext}"
    dest = target_dir / filename
    file_storage.save(str(dest))

    if os.path.getsize(dest) == 0:
        dest.unlink(missing_ok=True)
        raise ValueError("Uploaded file is empty")

    return f"{safe_subfolder}/{filename}"
