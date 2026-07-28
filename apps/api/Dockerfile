# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /opt

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/.venv \
    PATH="/opt/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
COPY packages ./packages
COPY apps/api ./apps/api
COPY apps/workers ./apps/workers

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package marta-api

WORKDIR /opt/apps/api
EXPOSE 8000

CMD ["sh", "-c", "alembic -c /opt/packages/db/alembic.ini upgrade head && uvicorn marta_api.main:app --host 0.0.0.0 --port 8000"]
