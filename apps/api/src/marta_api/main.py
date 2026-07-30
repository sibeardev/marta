"""FastAPI application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from marta_api.db.seed import seed_demo_data
from marta_api.routers import auth, chat, documents, health, search
from marta_core.logging import setup_logging
from marta_core.redis_client import close_redis
from marta_core.settings import settings
from marta_db.session import SessionLocal
from marta_workers.broker import shutdown_broker, startup_broker


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    await startup_broker()
    if settings.debug:
        async with SessionLocal() as session:
            await seed_demo_data(session)
    yield
    await shutdown_broker()
    await close_redis()


app = FastAPI(title="Marta API", version="0.1.0", lifespan=lifespan, debug=settings.debug)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")

Instrumentator().instrument(app).expose(app, endpoint="/metrics")
