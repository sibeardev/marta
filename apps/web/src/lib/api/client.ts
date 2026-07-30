import { goto } from '$app/navigation';
import { getApiBaseUrl, getStoredToken, setStoredToken } from '$lib/api/config';

export class ApiError extends Error {
	status: number;

	constructor(status: number, message: string) {
		super(message);
		this.name = 'ApiError';
		this.status = status;
	}
}

type ApiFetchOptions = RequestInit & {
	/** Skip Authorization header (e.g. login). */
	skipAuth?: boolean;
	/** Do not redirect to /login on 401. */
	skipAuthRedirect?: boolean;
};

let unauthorizedHandler: (() => void) | null = null;

/** Register session cleanup when API returns 401. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
	unauthorizedHandler = handler;
}

export async function handleUnauthorized(): Promise<never> {
	setStoredToken(null);
	unauthorizedHandler?.();
	await goto('/login');
	throw new ApiError(401, 'Unauthorized');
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

export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
	const { skipAuth = false, skipAuthRedirect = false, headers, ...init } = options;
	const url = `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`;

	const requestHeaders = new Headers(headers);
	if (!requestHeaders.has('Accept')) {
		requestHeaders.set('Accept', 'application/json');
	}

	if (!skipAuth) {
		const token = getStoredToken();
		if (token) {
			requestHeaders.set('Authorization', `Bearer ${token}`);
		}
	}

	const response = await fetch(url, { ...init, headers: requestHeaders });

	if (response.status === 401 && !skipAuthRedirect) {
		await handleUnauthorized();
	}

	if (!response.ok) {
		throw new ApiError(response.status, await readErrorMessage(response));
	}

	if (response.status === 204) {
		return undefined as T;
	}

	return (await response.json()) as T;
}
