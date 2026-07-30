"""Prompt assembly for RAG chat with Ollama."""

from __future__ import annotations

from collections.abc import Sequence

from marta_contracts.chat import ChatMessage, ContextChunk

DEFAULT_HISTORY_LIMIT = 10

SYSTEM_PROMPT = """\
Ты корпоративный ассистент Marta. Отвечай на вопросы пользователя \
только на основе предоставленного контекста из документов.

Правила:
- Используй только факты из контекста.
- Если контекста недостаточно или он пуст — явно скажи, что в \
загруженных документах нет нужной информации.
- Не выдумывай факты и не опирайся на внешние знания.
- Отвечай на языке вопроса пользователя.
- Будь кратким и точным.
"""

EMPTY_CONTEXT_INSTRUCTION = """\
Контекст пуст — релевантных фрагментов документов нет.
Сообщи пользователю, что в загруженных документах нет нужной информации. \
Не используй внешние знания и не предлагай вымышленные факты.
"""


def format_context(chunks: Sequence[ContextChunk]) -> str:
    """Render RAG chunks as numbered context blocks."""
    if not chunks:
        return "Контекст отсутствует."

    blocks: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        title = chunk.document_title or "без названия"
        page = f", стр. {chunk.page_number}" if chunk.page_number is not None else ""
        blocks.append(f"[{index}] {title}{page}:\n{chunk.text}")
    return "\n\n".join(blocks)


def build_messages(
    *,
    message: str,
    history: Sequence[ChatMessage] = (),
    context: Sequence[ContextChunk] = (),
    history_limit: int = DEFAULT_HISTORY_LIMIT,
) -> list[dict[str, str]]:
    """Build Ollama chat messages: system + trimmed history + user."""
    system_content = f"{SYSTEM_PROMPT}\n\nКонтекст:\n{format_context(context)}"
    if not context:
        system_content = f"{system_content}\n\n{EMPTY_CONTEXT_INSTRUCTION}"
    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_content},
    ]

    trimmed = [
        item
        for item in history
        if item.role in {"user", "assistant"} and item.content.strip()
    ]
    if history_limit > 0:
        trimmed = trimmed[-history_limit:]

    for item in trimmed:
        messages.append({"role": item.role, "content": item.content})

    messages.append({"role": "user", "content": message})
    return messages
