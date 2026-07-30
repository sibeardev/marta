import { apiFetch } from '$lib/api/client';
import type { DocumentResponse } from '$lib/types';

export function listDocuments(): Promise<DocumentResponse[]> {
	return apiFetch<DocumentResponse[]>('/api/v1/documents');
}

export function getDocument(id: string): Promise<DocumentResponse> {
	return apiFetch<DocumentResponse>(`/api/v1/documents/${id}`);
}

export function uploadDocument(file: File): Promise<DocumentResponse> {
	const body = new FormData();
	body.append('file', file);
	return apiFetch<DocumentResponse>('/api/v1/documents', {
		method: 'POST',
		body
	});
}

export function reindexDocument(id: string): Promise<DocumentResponse> {
	return apiFetch<DocumentResponse>(`/api/v1/documents/${id}/reindex`, {
		method: 'POST'
	});
}
