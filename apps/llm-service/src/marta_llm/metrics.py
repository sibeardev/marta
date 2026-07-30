"""Prometheus metrics for LLM service."""

from __future__ import annotations

from prometheus_client import Counter

# Exposed as llm_tokens_total (prometheus_client appends _total).
LLM_TOKENS = Counter(
    "llm_tokens",
    "Number of token chunks streamed from Ollama via /chat/stream",
)
