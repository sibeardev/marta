.PHONY: up down build migrate test test-integration lint fmt install logs ps

COMPOSE := docker compose -f infra/docker-compose.yml

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

build:
	$(COMPOSE) build

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps

migrate:
	$(COMPOSE) exec api alembic -c /opt/packages/db/alembic.ini upgrade head

test:
	uv run pytest

test-integration:
	uv run pytest tests/integration -v -m integration

lint:
	uv run ruff check .
	uv run mypy .

fmt:
	uv run ruff format .
	uv run ruff check --fix .

install:
	uv sync --all-packages --group dev
