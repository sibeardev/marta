"""Unit tests for auth routes."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from marta_api.auth.deps import get_current_user
from marta_api.main import app
from marta_api.repositories.users import UserRepository
from tests.unit.fakes import FakeUserRepository


def test_login_returns_token(client: TestClient, member_user) -> None:
    user_repo = FakeUserRepository([member_user])
    app.dependency_overrides[UserRepository] = lambda: user_repo

    with patch("marta_api.routers.auth.verify_password", return_value=True):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": member_user.email, "password": "member123"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_rejects_invalid_credentials(client: TestClient, member_user) -> None:
    app.dependency_overrides[UserRepository] = lambda: FakeUserRepository([member_user])

    with patch("marta_api.routers.auth.verify_password", return_value=False):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": member_user.email, "password": "wrong"},
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_me_returns_current_user(client: TestClient, member_user, override_user) -> None:
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer fake"})

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == member_user.email
    assert body["role"] == member_user.role
    assert "tenant_id" not in body


def test_me_requires_auth(client: TestClient) -> None:
    app.dependency_overrides.pop(get_current_user, None)

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
