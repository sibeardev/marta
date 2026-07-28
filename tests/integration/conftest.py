"""Shared fixtures for API integration tests."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from marta_api.dependencies import get_document_pipeline
from marta_api.main import app
from marta_core.s3 import s3_client
from marta_core.settings import settings
from tests.integration.db import (
    ensure_database_sync,
    run_migrations,
    services_available,
    truncate_all_sync,
)

pytestmark = pytest.mark.integration

MEMBER_EMAIL = "member@example.com"
MEMBER_PASSWORD = "member123"
VIEWER_EMAIL = "viewer@example.com"
VIEWER_PASSWORD = "viewer123"
SAMPLE_PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n%%EOF"


@pytest.fixture(scope="session")
def integration_services() -> None:
    if not services_available():
        pytest.skip(
            "PostgreSQL and MinIO must be running "
            "(docker compose -f infra/docker-compose.yml up -d postgres minio minio-init)"
        )


@pytest.fixture(scope="session")
def integration_database(integration_services: None) -> str:
    database_url = settings.database_url
    ensure_database_sync(database_url)
    run_migrations(database_url)
    asyncio.run(_ensure_s3_bucket())
    return database_url


@pytest.fixture
def client(
    integration_database: str,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    async def _noop_broker_startup() -> None:
        return None

    async def _noop_broker_shutdown() -> None:
        return None

    async def _noop_pipeline(*_args: object, **_kwargs: object) -> str:
        return "test-task-id"

    import marta_api.main as main_module

    original_startup = main_module.startup_broker
    original_shutdown = main_module.shutdown_broker
    main_module.startup_broker = _noop_broker_startup
    main_module.shutdown_broker = _noop_broker_shutdown
    pipeline_starter = type(
        "_PipelineStarter",
        (),
        {"start": staticmethod(_noop_pipeline)},
    )()
    app.dependency_overrides[get_document_pipeline] = lambda: pipeline_starter

    asyncio.run(_reset_app_engine())
    truncate_all_sync(integration_database)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    main_module.startup_broker = original_startup
    main_module.shutdown_broker = original_shutdown
    asyncio.run(_reset_app_engine())


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def login(client: TestClient, *, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


async def _ensure_s3_bucket() -> None:
    bucket = settings.s3_bucket
    async with s3_client() as client:
        try:
            await client.head_bucket(Bucket=bucket)
        except client.exceptions.ClientError:
            await client.create_bucket(Bucket=bucket)


async def _reset_app_engine() -> None:
    from marta_db.session import engine

    await engine.dispose()
