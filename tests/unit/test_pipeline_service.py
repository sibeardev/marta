from __future__ import annotations

import pytest

from marta_api.services import documents as documents_service
from marta_core.enums import DocumentStatus
from marta_db.models import User
from tests.unit.fakes import FakeDocumentPipelineStarter, FakeDocumentRepository


@pytest.mark.asyncio
async def test_reindex_document_resets_state(member_user: User) -> None:
    document_repo = FakeDocumentRepository()
    pipeline_starter = FakeDocumentPipelineStarter()
    document = documents_service._build_document(
        user=member_user,
        filename="policy.pdf",
        content=b"%PDF-1.4",
        content_type="application/pdf",
    )
    document.status = DocumentStatus.FAILED.value
    document.error_message = "boom"
    document.s3_text_key = "doc/extracted.txt"
    document.page_count = 5

    task_id = await documents_service.reindex_document(
        document=document,
        pipeline=pipeline_starter,
        reset_processing_artifacts=document_repo.reset_processing_artifacts,
        update_document=document_repo.update_document,
    )

    assert task_id == "task-1"
    assert document.status == DocumentStatus.PENDING.value
    assert document.error_message is None
    assert document.s3_text_key is None
    assert document.page_count is None
    assert document_repo.reset_ids == [str(document.id)]
    assert pipeline_starter.started_ids == [document.id]
