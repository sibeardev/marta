"""Unit tests for document upload service."""

from __future__ import annotations

import hashlib
from unittest.mock import AsyncMock, patch

import pytest

from marta_api.services import documents as documents_service
from marta_core.enums import DocumentStatus
from marta_db.models import User
from tests.unit.fakes import FakeDocumentPipelineStarter, FakeDocumentRepository


@pytest.mark.asyncio
async def test_build_document(member_user: User) -> None:
    content = b"%PDF-1.4 test"

    document = documents_service._build_document(
        user=member_user,
        filename="reports/policy.pdf",
        content=content,
        content_type="application/pdf",
    )

    assert document.title == "policy.pdf"
    assert document.mime_type == "application/pdf"
    assert document.checksum_sha256 == hashlib.sha256(content).hexdigest()
    assert str(document.id) in document.s3_original_key
    assert document.created_by == member_user.id


@pytest.mark.asyncio
async def test_upload_document_success(member_user: User) -> None:
    document_repo = FakeDocumentRepository()
    pipeline_starter = FakeDocumentPipelineStarter()
    content = b"%PDF-1.4 sample"

    with patch.object(
        documents_service.s3,
        "upload_bytes",
        new=AsyncMock(return_value="s3-key"),
    ):
        document = await documents_service.upload_document(
            document_repo=document_repo,
            pipeline=pipeline_starter,
            user=member_user,
            filename="policy.pdf",
            content=content,
            content_type="application/pdf",
        )

    assert document.title == "policy.pdf"
    assert document.status == DocumentStatus.PENDING.value
    assert document.s3_original_key.endswith("/policy.pdf")
    assert document.created_by == member_user.id
    assert len(document_repo.created) == 1
    assert pipeline_starter.started_ids == [document.id]


@pytest.mark.asyncio
async def test_upload_document_rejects_invalid_mime(member_user: User) -> None:
    with pytest.raises(ValueError, match="MIME"):
        await documents_service.upload_document(
            document_repo=FakeDocumentRepository(),
            pipeline=FakeDocumentPipelineStarter(),
            user=member_user,
            filename="notes.txt",
            content=b"hello",
            content_type="text/plain",
        )
