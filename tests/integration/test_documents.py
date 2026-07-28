"""Integration tests for document endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.integration.conftest import (
    MEMBER_EMAIL,
    MEMBER_PASSWORD,
    SAMPLE_PDF,
    VIEWER_EMAIL,
    VIEWER_PASSWORD,
    auth_header,
    login,
)


def test_upload_list_and_get_document(client: TestClient) -> None:
    token = login(client, email=MEMBER_EMAIL, password=MEMBER_PASSWORD)
    headers = auth_header(token)

    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("policy.pdf", SAMPLE_PDF, "application/pdf")},
    )

    assert upload.status_code == 202, upload.text
    uploaded = upload.json()
    assert uploaded["title"] == "policy.pdf"
    assert uploaded["status"] == "pending"
    assert uploaded["mime_type"] == "application/pdf"
    assert uploaded["created_at"] is not None
    assert uploaded["error_message"] is None
    assert uploaded["task_id"] is None
    document_id = uploaded["id"]
    assert document_id

    listed = client.get("/api/v1/documents", headers=headers)

    assert listed.status_code == 200
    documents = listed.json()
    assert len(documents) == 1
    assert documents[0]["id"] == document_id
    assert documents[0]["title"] == "policy.pdf"
    assert documents[0]["status"] == "pending"
    assert documents[0]["mime_type"] == "application/pdf"
    assert documents[0]["created_at"] is not None
    assert documents[0]["error_message"] is None
    assert documents[0]["task_id"] is None

    fetched = client.get(f"/api/v1/documents/{document_id}", headers=headers)

    assert fetched.status_code == 200
    document = fetched.json()
    assert document["id"] == document_id
    assert document["title"] == "policy.pdf"
    assert document["mime_type"] == "application/pdf"


def test_upload_rejects_invalid_mime_type(client: TestClient) -> None:
    token = login(client, email=MEMBER_EMAIL, password=MEMBER_PASSWORD)

    response = client.post(
        "/api/v1/documents",
        headers=auth_header(token),
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_forbidden_for_viewer(client: TestClient) -> None:
    token = login(client, email=VIEWER_EMAIL, password=VIEWER_PASSWORD)

    response = client.post(
        "/api/v1/documents",
        headers=auth_header(token),
        files={"file": ("policy.pdf", SAMPLE_PDF, "application/pdf")},
    )

    assert response.status_code == 403


def test_get_document_returns_404_for_missing(client: TestClient) -> None:
    token = login(client, email=MEMBER_EMAIL, password=MEMBER_PASSWORD)

    response = client.get(
        "/api/v1/documents/55555555-5555-5555-5555-555555555555",
        headers=auth_header(token),
    )

    assert response.status_code == 404
