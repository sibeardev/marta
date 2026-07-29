"""Unit tests for EmbeddingService."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from marta_core.enums import EmbedMode
from marta_embedding.model import EmbeddingService


def test_load_initializes_sentence_transformer() -> None:
    service = EmbeddingService(model_name="test-model", dim=384)

    with patch("sentence_transformers.SentenceTransformer") as mock_cls:
        mock_cls.return_value = MagicMock()
        service.load()

    mock_cls.assert_called_once_with("test-model")
    assert service.is_loaded


def test_load_is_idempotent() -> None:
    service = EmbeddingService(model_name="test-model", dim=384)

    with patch("sentence_transformers.SentenceTransformer") as mock_cls:
        mock_cls.return_value = MagicMock()
        service.load()
        service.load()

    mock_cls.assert_called_once()


def test_encode_passages_raises_when_model_not_loaded() -> None:
    service = EmbeddingService(model_name="test-model", dim=2)

    with pytest.raises(RuntimeError, match="not loaded"):
        service.encode(["hello"], mode=EmbedMode.PASSAGE)


def test_encode_passages_uses_passage_prefix_and_returns_vectors() -> None:
    service = EmbeddingService(model_name="test-model", dim=2)
    mock_model = MagicMock()
    mock_model.encode.return_value = [[1.0, 0.0], [0.0, 1.0]]
    service._model = mock_model

    result = service.encode(["hello", "world"], mode=EmbedMode.PASSAGE)

    mock_model.encode.assert_called_once_with(
        ["passage: hello", "passage: world"],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    assert result == [[1.0, 0.0], [0.0, 1.0]]


def test_encode_passages_rejects_wrong_dimension() -> None:
    service = EmbeddingService(model_name="test-model", dim=3)
    mock_model = MagicMock()
    mock_model.encode.return_value = [[1.0, 0.0]]
    service._model = mock_model

    with pytest.raises(ValueError, match="unexpected dimension"):
        service.encode(["hello"], mode=EmbedMode.PASSAGE)


def test_encode_queries_uses_query_prefix() -> None:
    service = EmbeddingService(model_name="test-model", dim=2)
    mock_model = MagicMock()
    mock_model.encode.return_value = [[1.0, 0.0]]
    service._model = mock_model

    result = service.encode(["search term"], mode=EmbedMode.QUERY)

    mock_model.encode.assert_called_once_with(
        ["query: search term"],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    assert result == [[1.0, 0.0]]


def test_encode_queries_raises_when_model_not_loaded() -> None:
    service = EmbeddingService(model_name="test-model", dim=2)

    with pytest.raises(RuntimeError, match="not loaded"):
        service.encode(["hello"], mode=EmbedMode.QUERY)
