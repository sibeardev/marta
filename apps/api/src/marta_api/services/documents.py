"""Document upload and query services."""

from __future__ import annotations

import hashlib
import logging
import uuid
from collections.abc import Awaitable, Callable
from pathlib import PurePosixPath

from marta_api.dependencies import DocumentPipelineDep, DocumentRepositoryDep
from marta_api.services.pipeline import DocumentPipeline
from marta_api.services.validation import FileValidationError, validate_upload
from marta_core import s3
from marta_core.enums import DocumentStatus
from marta_db.models import Document, User

logger = logging.getLogger(__name__)


def _build_document(
    *, user: User, filename: str, content: bytes, content_type: str | None
) -> Document:
    document_id = uuid.uuid7()
    safe_name = PurePosixPath(filename).name or "document.pdf"
    mime_type = content_type or "application/pdf"
    s3_key = f"{document_id}/{safe_name}"
    checksum = hashlib.sha256(content).hexdigest()

    return Document(
        id=document_id,
        title=safe_name,
        mime_type=mime_type,
        status=DocumentStatus.PENDING.value,
        s3_original_key=s3_key,
        checksum_sha256=checksum,
        created_by=user.id,
    )


async def upload_document(
    document_repo: DocumentRepositoryDep,
    pipeline: DocumentPipelineDep,
    user: User,
    filename: str,
    content: bytes,
    content_type: str | None,
) -> Document:
    try:
        validate_upload(content=content, content_type=content_type, filename=filename)
    except FileValidationError as exc:
        raise ValueError(str(exc)) from exc

    document = _build_document(
        user=user,
        filename=filename,
        content=content,
        content_type=content_type,
    )
    await s3.upload_bytes(
        key=document.s3_original_key,
        content=content,
        content_type=document.mime_type,
    )
    document = await document_repo.create_document(document)
    logger.info(
        "Document uploaded", extra={"extra_data": {"document_id": str(document.id)}}
    )
    await pipeline.start(document_id=document.id)

    return document


async def reindex_document(
    *,
    document: Document,
    pipeline: DocumentPipeline,
    reset_processing_artifacts: Callable[[uuid.UUID], Awaitable[None]],
    update_document: Callable[[Document], Awaitable[Document]],
) -> str:
    await reset_processing_artifacts(document.id)

    document.status = DocumentStatus.PENDING.value
    document.error_message = None
    document.s3_text_key = None
    document.page_count = None
    await update_document(document)
    return await pipeline.start(document_id=document.id)
