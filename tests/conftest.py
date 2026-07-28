"""Root pytest configuration — set service URLs before app imports."""

from __future__ import annotations

import os

os.environ.setdefault(
    "MARTA_DATABASE_URL",
    os.getenv(
        "MARTA_TEST_DATABASE_URL",
        "postgresql+asyncpg://marta:martapass@localhost:5432/marta_integration_test",
    ),
)
os.environ.setdefault("MARTA_S3_ENDPOINT", "http://localhost:9000")
os.environ.setdefault("MARTA_S3_ACCESS_KEY", "marta")
os.environ.setdefault("MARTA_S3_SECRET_KEY", "martapass")
os.environ.setdefault("MARTA_S3_BUCKET", "marta-integration-test")
os.environ.setdefault("MARTA_JWT_SECRET", "integration-test-secret")
os.environ.setdefault("MARTA_REDIS_URL", "redis://localhost:6379/0")
