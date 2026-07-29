"""SentenceTransformer wrapper for multilingual-e5 embeddings."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from marta_core.enums import EmbedMode
from marta_core.settings import settings

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

_PREFIXES = {
    EmbedMode.PASSAGE: "passage: ",
    EmbedMode.QUERY: "query: ",
}


class EmbeddingService:
    """Loads one embedding model and encodes document passages."""

    def __init__(self, model_name: str, *, dim: int) -> None:
        self.model_name = model_name
        self.dim = dim
        self._model: SentenceTransformer | None = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        if self._model is not None:
            return

        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model %s", self.model_name)
        self._model = SentenceTransformer(self.model_name)
        logger.info(
            "Embedding model ready",
            extra={"extra_data": {"model": self.model_name, "dim": self.dim}},
        )

    def encode(self, texts: list[str], *, mode: EmbedMode) -> list[list[float]]:
        if self._model is None:
            msg = "Embedding model is not loaded; call load() first"
            raise RuntimeError(msg)
        prefix = _PREFIXES[mode]
        prefixed = [f"{prefix}{text}" for text in texts]
        vectors = self._model.encode(
            prefixed,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        embeddings: list[list[float]] = []
        for vector in vectors:
            values = [float(value) for value in vector]
            if len(values) != self.dim:
                msg = (
                    f"Embedding vector has unexpected dimension: "
                    f"got {len(values)}, expected {self.dim}"
                )
                raise ValueError(msg)
            embeddings.append(values)
        return embeddings


embedding_service = EmbeddingService(
    model_name=settings.embedding_model,
    dim=settings.embedding_dim,
)
