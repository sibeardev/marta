import { ApiError, handleUnauthorized } from '$lib/api/client';
import { getApiBaseUrl, getStoredToken } from '$lib/api/config';
import type { ChatMessage, ChatStreamEvent, ContextChunk } from '$lib/types';

export type StreamChatRequest = {
	message: string;
	history?: ChatMessage[];
};

export type StreamChatHandlers = {
	onEvent: (event: ChatStreamEvent) => void;
	signal?: AbortSignal;
};

function isChatStreamEvent(value: unknown): value is ChatStreamEvent {
	if (!value || typeof value !== 'object') return false;
	const type = (value as { type?: unknown }).type;
	return type === 'token' || type === 'citation' || type === 'done' || type === 'error';
}

function normalizeEvent(raw: ChatStreamEvent): ChatStreamEvent {
	return {
		type: raw.type,
		content: raw.content ?? null,
		citations: (raw.citations as ContextChunk[] | null | undefined) ?? null
	};
}

async function readErrorMessage(response: Response): Promise<string> {
	try {
		const body: unknown = await response.json();
		if (body && typeof body === 'object' && 'detail' in body) {
			const detail = (body as { detail: unknown }).detail;
			if (typeof detail === 'string') return detail;
			if (Array.isArray(detail)) {
				return detail
					.map((item) => {
						if (item && typeof item === 'object' && 'msg' in item) {
							return String((item as { msg: unknown }).msg);
						}
						return String(item);
					})
					.join(', ');
			}
		}
	} catch {
		// ignore JSON parse errors
	}
	return response.statusText || `Request failed (${response.status})`;
}

function parseSseBlock(block: string): ChatStreamEvent | null {
	const dataLines: string[] = [];
	for (const line of block.split('\n')) {
		if (line.startsWith('data:')) {
			dataLines.push(line.slice(5).trimStart());
		}
	}
	if (dataLines.length === 0) return null;
	const payload = dataLines.join('\n').trim();
	if (!payload || payload === '[DONE]') return null;
	const parsed: unknown = JSON.parse(payload);
	if (!isChatStreamEvent(parsed)) {
		throw new Error('Unexpected chat stream event');
	}
	return normalizeEvent(parsed);
}

export async function streamChat(
	body: StreamChatRequest,
	handlers: StreamChatHandlers
): Promise<void> {
	const token = getStoredToken();
	const response = await fetch(`${getApiBaseUrl()}/api/v1/chat/stream`, {
		method: 'POST',
		headers: {
			Accept: 'text/event-stream',
			'Content-Type': 'application/json',
			...(token ? { Authorization: `Bearer ${token}` } : {})
		},
		body: JSON.stringify({
			message: body.message,
			history: body.history ?? []
		}),
		signal: handlers.signal
	}).catch((error: unknown) => {
		if (error instanceof TypeError) {
			throw new ApiError(0, `Cannot reach the API at ${getApiBaseUrl()}. Is it running?`);
		}
		throw error;
	});

	if (response.status === 401) {
		await handleUnauthorized();
	}

	if (!response.ok) {
		const detail = await readErrorMessage(response);
		if (response.status === 503) {
			throw new ApiError(
				503,
				'The language model or retrieval pipeline is temporarily unavailable. Check llm-service, Ollama, and Qdrant.'
			);
		}
		if (response.status === 403) {
			throw new ApiError(403, detail || 'You do not have permission to use chat.');
		}
		throw new ApiError(response.status, detail);
	}

	if (!response.body) {
		throw new ApiError(502, 'Chat stream returned an empty body');
	}

	const reader = response.body.getReader();
	const decoder = new TextDecoder();
	let buffer = '';

	try {
		while (true) {
			const { done, value } = await reader.read();
			if (done) break;

			buffer += decoder.decode(value, { stream: true });
			const parts = buffer.split('\n\n');
			buffer = parts.pop() ?? '';

			for (const block of parts) {
				const trimmed = block.trim();
				if (!trimmed) continue;
				const event = parseSseBlock(trimmed);
				if (event) handlers.onEvent(event);
			}
		}

		const trailing = buffer.trim();
		if (trailing) {
			const event = parseSseBlock(trailing);
			if (event) handlers.onEvent(event);
		}
	} finally {
		reader.releaseLock();
	}
}
