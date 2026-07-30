import { apiFetch } from '$lib/api/client';
import type { SearchRequest, SearchResponse } from '$lib/types';

export function searchDocuments(body: SearchRequest): Promise<SearchResponse> {
	return apiFetch<SearchResponse>('/api/v1/search', {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({
			query: body.query,
			...(body.top_k != null ? { top_k: body.top_k } : {})
		})
	});
}
