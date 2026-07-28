"""Shared fixtures for API unit tests."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from marta_api.auth.deps import get_current_user
from marta_api.main import app
from marta_core.enums import DocumentStatus, UserRole
from marta_db.models import Document, User


@pytest.fixture
def member_user() -> User:
    return User(
        id=uuid.UUID("22222222-2222-2222-2222-222222222222"),
        email="member@example.com",
        password_hash="hashed",
        role=UserRole.MEMBER.value,
        is_active=True,
        created_at=datetime.now(UTC),
    )


@pytest.fixture
def viewer_user() -> User:
    return User(
        id=uuid.UUID("33333333-3333-3333-3333-333333333333"),
        email="viewer@example.com",
        password_hash="hashed",
        role=UserRole.VIEWER.value,
        is_active=True,
        created_at=datetime.now(UTC),
    )


@pytest.fixture
def sample_document(member_user: User) -> Document:
    document_id = uuid.UUID("55555555-5555-5555-5555-555555555555")
    document = Document(
        id=document_id,
        title="policy.pdf",
        mime_type="application/pdf",
        status=DocumentStatus.PENDING.value,
        s3_original_key=f"{document_id}/policy.pdf",
        checksum_sha256="a" * 64,
        created_by=member_user.id,
    )
    document.created_at = datetime.now(UTC)
    return document


@pytest.fixture
def override_user(member_user: User) -> Iterator[None]:
    async def _override() -> User:
        return member_user

    app.dependency_overrides[get_current_user] = _override
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    async def _noop_seed(_session: object) -> None:
        return None

    async def _noop_broker_startup() -> None:
        return None

    async def _noop_broker_shutdown() -> None:
        return None

    monkeypatch.setattr("marta_api.main.seed_demo_data", _noop_seed)
    monkeypatch.setattr("marta_api.main.startup_broker", _noop_broker_startup)
    monkeypatch.setattr("marta_api.main.shutdown_broker", _noop_broker_shutdown)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
