# Marta — Corporate RAG (прототип)

Локальный прототип RAG-платформы для корпоративных PDF: загрузка → извлечение текста → chunking → embeddings → индекс в Qdrant → chat с citations.

> ⚠️ MVP. Цель — проверить end-to-end пайплайн индексации и RAG-chat.

## Что уже работает

| Область | Статус |
|---|---|
| Auth (JWT), роли admin/member/viewer | ✅ |
| Upload PDF → S3 (MinIO) | ✅ |
| Pipeline `extract → chunk → embed` (Taskiq) | ✅ |
| Embeddings `multilingual-e5-small` (384-dim) | ✅ |
| Индексация в Qdrant | ✅ |
| Reindex документа | ✅ |
| Retrieval (`query:` + Qdrant top-k) | ✅ |
| LLM-service (Ollama streaming SSE) | ✅ |
| Chat API `POST /api/v1/chat/stream` + citations | ✅ |
| Web UI (SvelteKit) | ✅ auth, documents, search, chat SSE |

Документ проходит статусы: `pending → processing → ready | failed`.

Chat доступен ролям **admin** и **member** (`viewer` — чтение документов и search).

## Стек

| Слой | Технологии |
|---|---|
| API | Python 3.14, FastAPI, SQLAlchemy 2 (async), Alembic, JWT |
| Workers | Taskiq + Redis |
| Embeddings | sentence-transformers (`intfloat/multilingual-e5-small`) |
| LLM | Ollama (`qwen2.5:7b`) + `llm-service` (SSE proxy) |
| Storage | PostgreSQL 18, MinIO (S3), Qdrant, Redis |
| Observability | Prometheus, Grafana |
| Monorepo | `uv` workspace, Docker Compose |
| Frontend | SvelteKit + Tailwind + shadcn-svelte (`apps/web`) |

## Требования

- Docker + Docker Compose
- ~8–16 GB RAM (embedding-модель + Ollama; для 7B комфортнее от 16 GB)
- Опционально: [uv](https://docs.astral.sh/uv/) для локальной разработки и тестов
- Опционально: [pnpm](https://pnpm.io/installation) для Web UI
- Python 3.14+ (только для локального запуска без Docker-приложений)

Первый старт `embedding-service` скачивает модель с Hugging Face (~470 MB) — healthcheck ждёт до ~3 минут (`start_period: 180s`).

## Быстрый старт (Docker)

```bash
cp .env.example .env   # при необходимости поправь секреты
make up                # build + поднять стек
make ps                # дождись healthy у api / embedding-service / llm-service / workers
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
| LLM | http://localhost:8002/health |
| Qdrant | http://localhost:6333/dashboard |
| MinIO console | http://localhost:9001 (`marta` / `martapass`) |
| Grafana | http://localhost:3001 (`admin` / `admin`) |
| Prometheus | http://localhost:9090 |
| Ollama | http://localhost:11434 |
| Web UI | http://localhost:3000 |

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

**API (curl):**

1. `POST /api/v1/auth/login` → получить JWT
2. `POST /api/v1/documents` (multipart PDF) → `202`, статус `pending`
3. Поллить `GET /api/v1/documents/{id}` до `ready` (или `failed`)
4. `POST /api/v1/search` с `{"query":"..."}` → чанки со `score`
5. `POST /api/v1/chat/stream` с телом `{"message":"..."}` и заголовком `Authorization: Bearer <token>` → SSE-поток (`citation` / `token` / `done`)

**Web UI:**

1. `make ui-up` (или `pnpm --filter marta-web dev` при локальном API)
2. Открыть http://localhost:3000 → войти как `member@example.com` / `member123`
3. Documents → загрузить PDF → дождаться `ready`
4. Search → запрос по содержимому PDF → чанки со score
5. Chat → вопрос → стриминг ответа

Viewer (`viewer@example.com`) после логина попадает в Documents; Chat в навигации скрыт.

Пример search (после login и индексации PDF):

```bash
curl http://localhost:8000/api/v1/search \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"отпуск","top_k":5}'
```

Пример chat (после login и индексации PDF):

```bash
curl -N http://localhost:8000/api/v1/chat/stream \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"О чём документ?"}'
```

Миграции Alembic применяются при старте API.

## Локальная разработка

```bash
make install            # uv sync --all-packages --group dev + pnpm install
make test               # unit (+ тесты без внешних сервисов; ollama-smoke скипнется)
make test-integration   # нужен поднятый Postgres/MinIO
make test-ollama        # опционально: живые Ollama + llm-service
make lint
make fmt
make check-web          # svelte-check
make test-web           # Playwright e2e (API мокается, бэкенд не нужен)
```

### Web UI (локально)

Нужен [pnpm](https://pnpm.io/installation).

```bash
pnpm install
cp apps/web/.env.example apps/web/.env   # PUBLIC_API_URL=http://localhost:8000
pnpm --filter marta-web dev              # http://localhost:5173
```

Docker UI: `make ui-up` → http://localhost:3000.

- `PUBLIC_API_URL` задаётся **build-arg** образа (браузер ходит на хост API, по умолчанию `http://localhost:8000`).
- `WEB_ORIGIN` → `ORIGIN` контейнера (CSRF/adapter-node), по умолчанию `http://localhost:3000`.

E2E (один раз установить браузеры Playwright):

```bash
pnpm --filter marta-web exec playwright install chromium
make test-web
```

## Структура репозитория

```
apps/api                 FastAPI: auth, documents, chat, search, retrieval
apps/workers             Taskiq: extract → chunk → embed (+ upsert Qdrant)
apps/embedding-service   HTTP /embed (passage|query), /health
apps/llm-service         Ollama proxy: /chat/stream (SSE), /health
apps/web                 SvelteKit UI (auth / documents / search / chat)
packages/core            Settings, logging, S3, Qdrant, embedding client
packages/contracts       Общие Pydantic-схемы (auth, documents, embeddings, chat, search)
packages/db              SQLAlchemy models + Alembic
infra/                   Prometheus, Grafana
tests/                   unit, integration (+ optional ollama)
```

## Архитектура chat

```
Клиент → API /api/v1/chat/stream (JWT)
       → embedding-service /embed (mode=query)
       → Qdrant top-k
       → llm-service /chat/stream (message + context)
       → Ollama /api/chat (stream)
       → SSE: citation → token* → done
```

- **API** — auth, retrieval, оркестрация, прокси SSE
- **llm-service** — prompt + streaming к Ollama
- **embedding-service** — `passage:` при индексации, `query:` при поиске

## Важные детали прототипа

**Embeddings (E5).** Индексация: префикс `passage: `. Поиск: префикс `query:` через `/embed` с `mode=query`.

**Смена `MARTA_EMBEDDING_DIM` / модели.** Размерность зашита в коллекцию Qdrant. После смены dim:

```bash
docker compose down -v   # сотрёт Qdrant/Postgres volumes
make up
# затем reindex документов через API
```

**Ollama (LLM).** Модель не скачивается автоматически при старте. После `make up` выполни `make ollama-pull` — модель в volume `ollamadata` переживает рестарты. Ollama в Docker на CPU (~5–15 tokens/sec); быстрее — `qwen2.5:3b` через `MARTA_OLLAMA_MODEL` + `make ollama-pull OLLAMA_MODEL=qwen2.5:3b`.

**Пустой индекс.** Chat с пустым retrieval-контекстом разрешён: модель отвечает, что в документах нет нужной информации.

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
| `MARTA_LLM_SERVICE_URL` | URL llm-service (из API) |
| `MARTA_OLLAMA_URL` | URL Ollama (из llm-service) |
| `MARTA_OLLAMA_MODEL` | Модель Ollama (`qwen2.5:7b` по умолчанию) |
| `MARTA_RETRIEVAL_TOP_K` | Сколько чанков брать из Qdrant для chat |
| `MARTA_JWT_SECRET` | Подпись JWT |
| `MARTA_CORS_ORIGINS` | Разрешённые Origin для browser UI (JSON-список) |

## Roadmap (ориентир)

1. ~~Retrieval / search API + `query:` prefix для E5~~ ✅
2. ~~LLM-сервис (Ollama) + chat с citations~~ ✅
3. Web UI
4. Усиление безопасности и multi-tenant (если пойдёт дальше прототипа)
5. История чатов в PostgreSQL, фильтр retrieval по `document_id`
