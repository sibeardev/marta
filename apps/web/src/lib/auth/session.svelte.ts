import { goto } from '$app/navigation';
import { fetchMe, loginRequest } from '$lib/api/auth';
import { setUnauthorizedHandler } from '$lib/api/client';
import { getStoredToken, setStoredToken } from '$lib/api/config';
import type { UserInfo } from '$lib/types';

class AuthSession {
	token = $state<string | null>(null);
	user = $state<UserInfo | null>(null);
	ready = $state(false);

	get isAuthenticated(): boolean {
		return Boolean(this.token);
	}

	hydrate(): void {
		this.token = getStoredToken();
		this.ready = true;
	}

	clearLocal(): void {
		setStoredToken(null);
		this.token = null;
		this.user = null;
	}

	async ensureUser(): Promise<UserInfo | null> {
		if (!this.token) {
			this.user = null;
			return null;
		}
		if (this.user) return this.user;
		try {
			this.user = await fetchMe({ skipAuthRedirect: true });
			return this.user;
		} catch {
			this.clearLocal();
			return null;
		}
	}

	async login(email: string, password: string): Promise<UserInfo> {
		const tokens = await loginRequest({ email, password });
		setStoredToken(tokens.access_token);
		this.token = tokens.access_token;
		try {
			this.user = await fetchMe({ skipAuthRedirect: true });
			return this.user;
		} catch (error) {
			this.clearLocal();
			throw error;
		}
	}

	async logout(): Promise<void> {
		this.clearLocal();
		await goto('/login');
	}
}

export const session = new AuthSession();

setUnauthorizedHandler(() => {
	session.token = null;
	session.user = null;
});
