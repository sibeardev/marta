# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /opt

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/.venv \
    PATH="/opt/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./
COPY packages ./packages
COPY apps/workers ./apps/workers

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package marta-workers

CMD ["taskiq", "worker", "marta_workers.broker:broker", "marta_workers.tasks"]
