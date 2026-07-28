"""Unit tests for upload validation."""

import pytest

from marta_api.services.validation import FileValidationError, validate_upload


def test_validate_upload_accepts_pdf() -> None:
    validate_upload(
        content=b"%PDF-1.4 fake",
        content_type="application/pdf",
        filename="policy.pdf",
    )


def test_validate_upload_rejects_empty() -> None:
    with pytest.raises(FileValidationError, match="Empty"):
        validate_upload(content=b"", content_type="application/pdf", filename="a.pdf")


def test_validate_upload_rejects_mime() -> None:
    with pytest.raises(FileValidationError, match="MIME"):
        validate_upload(content=b"hello", content_type="text/plain", filename="a.txt")
