"""Upload file validation (size / MIME)."""

from marta_core.settings import settings


class FileValidationError(ValueError):
    pass


def validate_upload(*, content: bytes, content_type: str | None, filename: str) -> None:
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) == 0:
        raise FileValidationError("Empty file")
    if len(content) > max_bytes:
        raise FileValidationError(
            f"File exceeds max size of {settings.max_upload_size_mb} MB"
        )
    mime = (content_type or "").split(";")[0].strip().lower()
    if mime not in settings.allowed_mime_types:
        raise FileValidationError(f"MIME type not allowed: {mime or 'unknown'}")
    if not filename.lower().endswith(".pdf"):
        raise FileValidationError("Only PDF files are supported")
