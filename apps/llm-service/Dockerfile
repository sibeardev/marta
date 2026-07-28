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
COPY apps/llm-service ./apps/llm-service

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package marta-llm-service

EXPOSE 8002

CMD ["uvicorn", "marta_llm.main:app", "--host", "0.0.0.0", "--port", "8002"]
