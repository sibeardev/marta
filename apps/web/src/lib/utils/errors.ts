import { ApiError } from '$lib/api/client';
import { getApiBaseUrl } from '$lib/api/config';

function humanizeStatusMessage(status: number, detail: string): string {
	const text = detail.trim();
	if (status === 503) {
		const lower = text.toLowerCase();
		if (lower.includes('retrieval')) {
			return 'Search/retrieval is temporarily unavailable. Check embedding-service and Qdrant.';
		}
		if (lower.includes('llm')) {
			return 'The language model service is temporarily unavailable. Check llm-service and Ollama.';
		}
		return text || 'A backend service is temporarily unavailable. Try again shortly.';
	}
	if (status === 403) {
		return text || 'You do not have permission for this action.';
	}
	if (status === 0) {
		return `Cannot reach the API at ${getApiBaseUrl()}. Is it running?`;
	}
	return text || `Request failed (${status})`;
}

/** Map unknown errors (ApiError, network, etc.) to a user-facing string. */
export function formatAppError(error: unknown): string {
	if (error instanceof ApiError) {
		return humanizeStatusMessage(error.status, error.message);
	}
	if (error instanceof TypeError) {
		return humanizeStatusMessage(0, error.message);
	}
	if (error instanceof Error && error.message) {
		return error.message;
	}
	return 'Something went wrong. Please try again.';
}
