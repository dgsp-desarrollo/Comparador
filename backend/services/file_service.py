"""In-memory file storage service with validation."""

import os
import uuid

# In-memory store: file_id -> {"filename": str, "content": bytes}
_store: dict[str, dict] = {}

ALLOWED_EXTENSIONS = {".xlsx", ".xls"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def store_file(filename: str, content: bytes) -> str:
    """Store a file in memory and return a unique file ID."""
    file_id = uuid.uuid4().hex
    _store[file_id] = {
        "filename": filename,
        "content": content,
    }
    return file_id


def get_file(file_id: str) -> dict | None:
    """Retrieve a stored file record by ID, or None if not found."""
    return _store.get(file_id)


def delete_file(file_id: str) -> bool:
    """Remove a stored file by ID. Returns True if deleted, False if not found."""
    return _store.pop(file_id, None) is not None


def list_all() -> dict[str, dict]:
    """Return all stored files (shallow copy)."""
    return dict(_store)


def validate_file(filename: str, content: bytes) -> None:
    """Validate file extension and size. Raises ValueError on failure."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Invalid file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    if len(content) > MAX_FILE_SIZE:
        raise ValueError(
            f"File exceeds maximum size of {MAX_FILE_SIZE // (1024 * 1024)} MB"
        )
