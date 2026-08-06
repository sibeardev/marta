from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "MARTA_", "env_file": ".env", "extra": "ignore"}

    debug: bool = True

    # PostgreSQL
    database_url: str = "postgresql+asyncpg://marta:martapass@localhost:5432/marta_db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # MinIO / S3
    s3_endpoint: str = "http://localhost:9000"
    s3_access_key: str = "marta"
    s3_bucket: str = "marta-docs"
    s3_secret_key: SecretStr = SecretStr("martapass")

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "documents"

    # Embedding service
    embedding_service_url: str = "http://localhost:8001"
    embedding_model: str = "intfloat/multilingual-e5-small"

    # LLM service
    llm_service_url: str = "http://localhost:8002"
    ollama_model: str = "qwen2.5:7b"
    ollama_url: str = "http://localhost:11434"
    ollama_timeout_seconds: int = 120
    retrieval_top_k: int = 5
    retrieval_score_threshold: float | None = None

    # JWT
    jwt_secret: SecretStr = SecretStr("change-me-in-production")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # CORS (browser UI → API). Bearer auth — credentials not used.
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Limits
    max_upload_size_mb: int = 25
    allowed_mime_types: list[str] = ["application/pdf"]

    # Document processing
    # legacy = extract→chunk→embed (char sliding window); langchain = ingest_document
    ingestion_backend: Literal["legacy", "langchain"] = "legacy"
    chunk_size: int = 800
    chunk_overlap: int = 100
    # Used by LangChain token-aware splitters (ignored when ingestion_backend=legacy)
    chunk_size_tokens: int = 256
    chunk_overlap_tokens: int = 50
    embedding_dim: int = 384
    embedding_batch_size: int = 32
    pipeline_retry_count: int = 5


settings = Settings()
