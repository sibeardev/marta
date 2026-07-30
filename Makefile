.PHONY: help up down build migrate test test-integration test-ollama lint fmt install logs ps ollama-pull ui-up ui-down check-web test-web

help:
	@echo "Usage: make <target>"
	@echo "Targets:"
	@echo "  up - Start the services"
	@echo "  down - Stop the services"
	@echo "  build - Build the services"
	@echo "  logs - Follow the logs"
	@echo "  ps - List the services"
	@echo "  migrate - Run the migrations"
	@echo "  test - Run the tests"
	@echo "  test-integration - Run the integration tests"
	@echo "  test-ollama - Run optional Ollama/llm-service smoke tests"
	@echo "  lint - Run the linter"
	@echo "  fmt - Format the code"
	@echo "  install - Install the dependencies"
	@echo "  ollama-pull - Pull the LLM model into Ollama"
	@echo "  ui-up - Start stack including Web UI (compose profile ui)"
	@echo "  ui-down - Stop stack including Web UI profile"
	@echo "  check-web - svelte-check for apps/web"
	@echo "  test-web - Playwright e2e for apps/web (mocked API)"

up:
	docker compose up -d --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

ps:
	docker compose ps

migrate:
	docker compose exec api alembic -c /opt/packages/db/alembic.ini upgrade head

test:
	uv run pytest

test-integration:
	uv run pytest tests/integration -v -m integration

test-ollama:
	uv run pytest tests/integration -v -m ollama

lint:
	uv run ruff check .
	uv run mypy

fmt:
	uv run ruff format .
	uv run ruff check --fix .

install:
	uv sync --all-packages --group dev
	pnpm install

OLLAMA_MODEL ?= qwen2.5:7b

ollama-pull:
	docker compose exec ollama ollama pull $(OLLAMA_MODEL)

ui-up:
	docker compose --profile ui up -d --build

ui-down:
	docker compose --profile ui down

check-web:
	pnpm --filter marta-web check

test-web:
	pnpm --filter marta-web test:e2e
