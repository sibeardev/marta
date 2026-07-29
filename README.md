# Marta — Corporate RAG (прототип)

Локальный прототип RAG-платформы для корпоративных PDF: загрузка → извлечение текста → chunking → embeddings → индекс в Qdrant.

> ⚠️ MVP. Цель — проверить пайплайн индексации и заложить основу для следующих этапов.

## Что уже работает

| Область | Статус |
|---|---|
| Auth (JWT), роли admin/member/viewer | ✅ |
| Upload PDF → S3 (MinIO) | ✅ |
| Pipeline `extract → chunk → embed` (Taskiq) | ✅ |
| Embeddings `multilingual-e5-small` (384-dim) | ✅ |
| Индексация в Qdrant | ✅ |
| Reindex документа | ✅ |
| LLM / chat / retrieval API | ❌ stub |
| Web UI (Next.js) | ❌ заготовка, не в compose |

Документ проходит статусы: `pending → processing → ready | failed`.

## Стек

| Слой | Технологии |
|---|---|
| API | Python 3.14, FastAPI, SQLAlchemy 2 (async), Alembic, JWT |
| Workers | Taskiq + Redis |
| Embeddings | sentence-transformers (`intfloat/multilingual-e5-small`) |
| LLM (план) | Ollama (`qwen2.5:7b`), сервис-прокси пока stub |
| Storage | PostgreSQL 18, MinIO (S3), Qdrant, Redis |
| Observability | Prometheus, Grafana |
| Monorepo | `uv` workspace, Docker Compose |
| Frontend (план) | Next.js (`apps/web`, пока не поднят) |

## Требования

- Docker + Docker Compose
- ~8–16 GB RAM (embedding-модель + Ollama)
- Опционально: [uv](https://docs.astral.sh/uv/) для локальной разработки и тестов
- Python 3.14+ (только для локального запуска без Docker-приложений)

Первый старт `embedding-service` скачивает модель с Hugging Face (~470 MB) — healthcheck ждёт до ~3 минут (`start_period: 180s`).

## Быстрый старт (Docker)

```bash
cp .env.example .env   # при необходимости поправь секреты
make up                # build + поднять стек
make ps                # дождись healthy у api / embedding-service / workers
make ollama-pull       # скачать LLM-модель в Ollama (~4.7 GB, нужен один раз)
```

По умолчанию загружается `qwen2.5:7b`. Для другой модели передай `OLLAMA_MODEL`:

```bash
make ollama-pull OLLAMA_MODEL=qwen2.5:3b
```

Не забудь обновить `MARTA_OLLAMA_MODEL` в `.env`, чтобы `llm-service` использовал ту же модель.

Swagger: http://localhost:8000/docs

| Сервис | URL |
|---|---|
| API | http://localhost:8000 |
| Embedding | http://localhost:8001/health |
| LLM (stub) | http://localhost:8002/health |
| Qdrant | http://localhost:6333/dashboard |
| MinIO console | http://localhost:9001 (`marta` / `martapass`) |
| Grafana | http://localhost:3001 (`admin` / `admin`) |
| Prometheus | http://localhost:9090 |
| Ollama | http://localhost:11434 |

```bash
make logs    # логи всех сервисов
make down    # остановить (volumes сохраняются)
```

### Demo-пользователи

Пароль в скобках:

- `admin@example.com` (`admin123`) — admin
- `member@example.com` (`member123`) — member
- `viewer@example.com` (`viewer123`) — viewer

### Минимальный smoke-сценарий

1. `POST /api/v1/auth/login` → получить JWT
2. `POST /api/v1/documents` (multipart PDF) → `202`, статус `pending`
3. Поллить `GET /api/v1/documents/{id}` до `ready` (или `failed`)
4. Проверить точки в Qdrant (collection `documents`)

Миграции Alembic применяются при старте API.

## Локальная разработка (без Docker-приложений)

Полезные команды:

```bash
make test               # unit (+ всё, что не требует внешних сервисов)
make test-integration   # нужен поднятый Postgres/MinIO
make lint
make fmt
```

## Структура репозитория

```
apps/api                 FastAPI: auth, documents, health
apps/workers             Taskiq: extract → chunk → embed (+ upsert Qdrant)
apps/embedding-service   HTTP /embed, /health (e5-small)
apps/llm-service         Stub под Ollama proxy
apps/web                 Next.js UI (ещё не в compose)
packages/core            Settings, logging, S3, Qdrant helpers, enums
packages/contracts       Общие Pydantic-схемы (в т.ч. EmbedRequest/Response)
packages/db              SQLAlchemy models + Alembic
infra/                   Prometheus, Grafana
tests/                   unit, integration
```

## Важные детали прототипа

**Embeddings (E5).** При индексации тексты кодируются с префиксом `passage: `. Для будущего поиска запросов нужен префикс `query:` — пока retrieval API нет.

**Смена `MARTA_EMBEDDING_DIM` / модели.** Размерность зашита в коллекцию Qdrant. После смены dim:

```bash
docker compose down -v   # сотрёт Qdrant/Postgres volumes
make up
# затем reindex документов через API
```

**Ollama (LLM).** Модель `qwen2.5:7b` не скачивается автоматически при старте контейнера. После `make up` выполни `make ollama-pull` — модель сохраняется в volume `ollamadata` и переживает рестарты. Ollama работает на CPU внутри Docker (~5–15 tokens/sec); для более быстрой генерации можно переключиться на `qwen2.5:3b` через `MARTA_OLLAMA_MODEL` и make ollama-pull OLLAMA_MODEL=qwen2.5:3b.

**Первый boot embedding-service.** Модель кэшируется в volume `huggingface_cache`. Опционально `MARTA_HF_TOKEN` в `.env`, если Hugging Face режет анонимные скачивания.

**Только PDF.** `MARTA_MAX_UPLOAD_SIZE_MB` (по умолчанию 25), MIME: `application/pdf`.

**Секреты.** `.env.example` — шаблон для compose-сети (`postgres`, `minio`, …). Не коммить реальный `.env`. JWT-секрет в примере — только для локалки.

## Конфигурация

Переменные с префиксом `MARTA_` — см. `.env.example` и `packages/core/src/marta_core/settings.py`.

Ключевые:

| Переменная | Назначение |
|---|---|
| `MARTA_EMBEDDING_MODEL` | Hugging Face id модели |
| `MARTA_EMBEDDING_DIM` | Размерность вектора (должна совпадать с моделью и Qdrant) |
| `MARTA_CHUNK_SIZE` / `MARTA_CHUNK_OVERLAP` | Параметры чанкинга |
| `MARTA_OLLAMA_MODEL` | Модель для будущего LLM-сервиса |
| `MARTA_JWT_SECRET` | Подпись JWT |

## Roadmap (ориентир)

1. Retrieval / search API + `query:` prefix для E5
2. LLM-сервис (Ollama) + chat с citations
3. Web UI
4. Усиление безопасности и multi-tenant (если пойдёт дальше прототипа)
