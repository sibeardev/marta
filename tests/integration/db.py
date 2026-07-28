"""Database helpers for integration tests."""

from __future__ import annotations

import asyncio
import re
import socket
from pathlib import Path

import asyncpg
from alembic import command
from alembic.config import Config

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PACKAGE_ROOT = PROJECT_ROOT / "packages/db"
ALEMBIC_INI = DB_PACKAGE_ROOT / "alembic.ini"

TRUNCATE_TABLES = ("chunks", "document_pages", "documents", "users")


def services_available() -> bool:
    for port in (5432, 9000):
        try:
            with socket.create_connection(("localhost", port), timeout=1):
                pass
        except OSError:
            return False
    return True


def database_name(database_url: str) -> str:
    match = re.search(r"/([^/?]+)(?:\?|$)", database_url)
    if match is None:
        msg = f"Cannot parse database name from URL: {database_url}"
        raise ValueError(msg)
    return match.group(1)


async def ensure_database(database_url: str) -> None:
    db_name = database_name(database_url)
    conn = await asyncpg.connect(
        user="marta",
        password="martapass",
        host="localhost",
        port=5432,
        database="postgres",
    )
    try:
        exists = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1",
            db_name,
        )
        if not exists:
            await conn.execute(f'CREATE DATABASE "{db_name}"')
    finally:
        await conn.close()


def run_migrations(database_url: str) -> None:
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("sqlalchemy.url", database_url)
    cfg.set_main_option("script_location", str(DB_PACKAGE_ROOT / "alembic"))
    cfg.set_main_option("prepend_sys_path", str(DB_PACKAGE_ROOT / "src"))
    cfg.set_main_option("path_separator", "os")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


async def truncate_all(database_url: str) -> None:
    conn = await asyncpg.connect(dsn=_asyncpg_dsn(database_url))
    try:
        table_list = ", ".join(TRUNCATE_TABLES)
        await conn.execute(f"TRUNCATE TABLE {table_list} RESTART IDENTITY CASCADE")
    finally:
        await conn.close()


def _asyncpg_dsn(database_url: str) -> str:
    return database_url.replace("postgresql+asyncpg://", "postgresql://")


def ensure_database_sync(database_url: str) -> None:
    asyncio.run(ensure_database(database_url))


def truncate_all_sync(database_url: str) -> None:
    asyncio.run(truncate_all(database_url))
