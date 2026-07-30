"""Unit tests for LLM prompt assembly."""

from __future__ import annotations

import uuid

from marta_contracts.chat import ChatMessage, ContextChunk
from marta_llm.prompts import (
    EMPTY_CONTEXT_INSTRUCTION,
    SYSTEM_PROMPT,
    build_messages,
    format_context,
)


def _chunk(
    *,
    text: str,
    title: str | None = "policy.pdf",
    page: int | None = 2,
) -> ContextChunk:
    return ContextChunk(
        text=text,
        document_id=uuid.uuid4(),
        document_title=title,
        page_number=page,
        chunk_index=0,
        score=0.9,
    )


def test_format_context_empty() -> None:
    assert format_context([]) == "Контекст отсутствует."


def test_format_context_numbered_blocks() -> None:
    chunks = [
        _chunk(text="first", title="a.pdf", page=1),
        _chunk(text="second", title=None, page=None),
    ]

    rendered = format_context(chunks)

    assert "[1] a.pdf, стр. 1:\nfirst" in rendered
    assert "[2] без названия:\nsecond" in rendered


def test_build_messages_includes_system_context_and_user() -> None:
    messages = build_messages(
        message="Что в политике?",
        context=[_chunk(text="Отпуск 28 дней")],
    )

    assert messages[0]["role"] == "system"
    assert SYSTEM_PROMPT in messages[0]["content"]
    assert "[1] policy.pdf, стр. 2:\nОтпуск 28 дней" in messages[0]["content"]
    assert EMPTY_CONTEXT_INSTRUCTION not in messages[0]["content"]
    assert messages[-1] == {"role": "user", "content": "Что в политике?"}


def test_build_messages_empty_context_adds_disclaimer() -> None:
    messages = build_messages(message="Что в политике?")

    assert messages[0]["role"] == "system"
    assert "Контекст отсутствует." in messages[0]["content"]
    assert EMPTY_CONTEXT_INSTRUCTION in messages[0]["content"]
    assert messages[-1] == {"role": "user", "content": "Что в политике?"}


def test_build_messages_trims_history_and_skips_system() -> None:
    history = [
        ChatMessage(role="system", content="ignore me"),
        ChatMessage(role="user", content="q1"),
        ChatMessage(role="assistant", content="a1"),
        ChatMessage(role="user", content="q2"),
        ChatMessage(role="assistant", content="a2"),
        ChatMessage(role="user", content="   "),
        ChatMessage(role="user", content="q3"),
        ChatMessage(role="assistant", content="a3"),
    ]

    messages = build_messages(
        message="q4",
        history=history,
        history_limit=4,
    )

    assert [item["role"] for item in messages] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
        "user",
    ]
    assert [item["content"] for item in messages[1:]] == [
        "q2",
        "a2",
        "q3",
        "a3",
        "q4",
    ]
