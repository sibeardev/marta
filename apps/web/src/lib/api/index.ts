export { apiFetch, ApiError, setUnauthorizedHandler } from '$lib/api/client';
export { loginRequest, fetchMe } from '$lib/api/auth';
export { listDocuments, getDocument, uploadDocument, reindexDocument } from '$lib/api/documents';
export { searchDocuments } from '$lib/api/search';
export { getApiBaseUrl, getStoredToken, setStoredToken, TOKEN_KEY } from '$lib/api/config';
