# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /opt

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/.venv \
    PATH="/opt/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/opt/.cache/huggingface \
    TRANSFORMERS_CACHE=/opt/.cache/huggingface

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /opt/.cache/huggingface

COPY pyproject.toml uv.lock ./
COPY packages ./packages
COPY apps/embedding-service ./apps/embedding-service

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package marta-embedding-service

EXPOSE 8001

CMD ["uvicorn", "marta_embedding.main:app", "--host", "0.0.0.0", "--port", "8001"]
