export { apiFetch, ApiError, setUnauthorizedHandler, handleUnauthorized } from '$lib/api/client';
export { loginRequest, fetchMe } from '$lib/api/auth';
export { listDocuments, getDocument, uploadDocument, reindexDocument } from '$lib/api/documents';
export { searchDocuments } from '$lib/api/search';
export { streamChat } from '$lib/api/chat';
export { getApiBaseUrl, getStoredToken, setStoredToken, TOKEN_KEY } from '$lib/api/config';
