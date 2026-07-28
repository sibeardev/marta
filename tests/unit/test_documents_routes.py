"""Unit tests for document routes."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from marta_api.auth.deps import get_current_user
from marta_api.dependencies import get_document_pipeline
from marta_api.main import app
from marta_api.repositories.documents import DocumentRepository
from tests.unit.fakes import FakeDocumentPipelineStarter, FakeDocumentRepository

MISSING_DOCUMENT_ID = "55555555-5555-5555-5555-555555555555"


def test_upload_document_returns_202(
    client: TestClient,
    override_user,
) -> None:
    document_repo = FakeDocumentRepository()
    pipeline_starter = FakeDocumentPipelineStarter()
    app.dependency_overrides[DocumentRepository] = lambda: document_repo
    app.dependency_overrides[get_document_pipeline] = lambda: pipeline_starter

    with patch(
        "marta_api.services.documents.s3.upload_bytes",
        new=AsyncMock(return_value="s3-key"),
    ):
        response = client.post(
            "/api/v1/documents",
            headers={"Authorization": "Bearer fake"},
            files={"file": ("policy.pdf", b"%PDF-1.4 sample", "application/pdf")},
        )

    assert response.status_code == 202
    body = response.json()
    assert body["title"] == "policy.pdf"
    assert body["status"] == "pending"
    assert body["id"]
    assert body["mime_type"] == "application/pdf"
    assert body["created_at"]
    assert body["task_id"] is None
    assert len(pipeline_starter.started_ids) == 1


def test_upload_document_rejects_invalid_file(
    client: TestClient,
    override_user,
) -> None:
    response = client.post(
        "/api/v1/documents",
        headers={"Authorization": "Bearer fake"},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_document_forbidden_for_viewer(
    client: TestClient,
    viewer_user,
) -> None:
    async def _viewer_override():
        return viewer_user

    app.dependency_overrides[get_current_user] = _viewer_override

    response = client.post(
        "/api/v1/documents",
        headers={"Authorization": "Bearer fake"},
        files={"file": ("policy.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert response.status_code == 403


def test_list_documents_returns_documents(
    client: TestClient,
    sample_document,
    override_user,
) -> None:
    app.dependency_overrides[DocumentRepository] = lambda: FakeDocumentRepository(
        [sample_document]
    )

    response = client.get(
        "/api/v1/documents",
        headers={"Authorization": "Bearer fake"},
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["title"] == "policy.pdf"
    assert body[0]["id"] == str(sample_document.id)


def test_get_document_returns_404_when_missing(
    client: TestClient,
    override_user,
) -> None:
    app.dependency_overrides[DocumentRepository] = lambda: FakeDocumentRepository([])

    response = client.get(
        f"/api/v1/documents/{MISSING_DOCUMENT_ID}",
        headers={"Authorization": "Bearer fake"},
    )

    assert response.status_code == 404


def test_get_document_returns_document(
    client: TestClient,
    sample_document,
    override_user,
) -> None:
    app.dependency_overrides[DocumentRepository] = lambda: FakeDocumentRepository(
        [sample_document]
    )

    response = client.get(
        f"/api/v1/documents/{sample_document.id}",
        headers={"Authorization": "Bearer fake"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == sample_document.title
    assert body["id"] == str(sample_document.id)
    assert body["status"] == "pending"
