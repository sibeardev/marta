"""Integration tests for auth endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.integration.conftest import (
    MEMBER_EMAIL,
    MEMBER_PASSWORD,
    VIEWER_EMAIL,
    VIEWER_PASSWORD,
    auth_header,
    login,
)


def test_login_and_me_flow(client: TestClient) -> None:
    token = login(client, email=MEMBER_EMAIL, password=MEMBER_PASSWORD)

    response = client.get("/api/v1/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == MEMBER_EMAIL
    assert body["role"] == "member"
    assert "tenant_id" not in body


def test_login_rejects_invalid_credentials(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": MEMBER_EMAIL, "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_me_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_viewer_can_authenticate(client: TestClient) -> None:
    token = login(client, email=VIEWER_EMAIL, password=VIEWER_PASSWORD)

    response = client.get("/api/v1/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    assert response.json()["role"] == "viewer"
