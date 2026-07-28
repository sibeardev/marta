# Marta — Corporate RAG Platform

MVP платформы для работы с корпоративной документацией: загрузка PDF, извлечение текста, chunking, embeddings (multilingual-e5-small), векторный поиск (Qdrant), генерация ответов через LLM (Ollama) с citations.

## Quick Start (Docker)

```bash
cp .env.example .env   # опционально, для переопределения секретов
make up                # build + поднять весь стек
```

API (миграции применяются при старте): http://localhost:8000/docs

| Сервис | URL |
|---|---|
| API | http://localhost:8000 |
| Embedding (stub) | http://localhost:8001/health |
| LLM (stub) | http://localhost:8002/health |
| MinIO console | http://localhost:9001 |
| Grafana | http://localhost:3001 |
| Prometheus | http://localhost:9090 |
| Ollama | http://localhost:11434 |

```bash
make logs   # логи
make ps     # статус
make down   # остановить
```

Seed users (password in parentheses):

- `admin@example.com` (admin123) — admin
- `member@example.com` (member123) — member
- `viewer@example.com` (viewer123) — viewer

## Local Python (без Docker-приложений)

Datastores в Docker, API на хосте:

```bash
make install
docker compose -f infra/docker-compose.yml up -d postgres redis minio minio-init qdrant
make api
```

## Structure

```
apps/api                — FastAPI REST + SSE
apps/workers            — Taskiq pipeline
apps/embedding-service  — multilingual-e5-small embeddings
apps/llm-service        — Ollama proxy
apps/web                — Next.js UI (этап 5)
packages/core           — Config, logging, enums
packages/contracts      — Pydantic schemas
infra/                  — docker-compose.yml, Prometheus, Grafana
tests/                  — unit, integration, e2e
```

## Stack

Python 3.14, FastAPI, SQLAlchemy 2, Alembic, Taskiq + Redis, Qdrant, MinIO, PostgreSQL, Ollama, Next.js 15.
