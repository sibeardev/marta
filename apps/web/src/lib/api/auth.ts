import { apiFetch } from '$lib/api/client';
import type { LoginRequest, TokenResponse, UserInfo } from '$lib/types';

export function loginRequest(body: LoginRequest): Promise<TokenResponse> {
	return apiFetch<TokenResponse>('/api/v1/auth/login', {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(body),
		skipAuth: true,
		skipAuthRedirect: true
	});
}

export function fetchMe(options?: { skipAuthRedirect?: boolean }): Promise<UserInfo> {
	return apiFetch<UserInfo>('/api/v1/auth/me', options);
}
