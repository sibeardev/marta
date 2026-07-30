import type { Page, Route } from '@playwright/test';

export const API_BASE = 'http://localhost:8000';

export type MockUser = {
	id: string;
	email: string;
	role: 'admin' | 'member' | 'viewer';
};

export const memberUser: MockUser = {
	id: '11111111-1111-1111-1111-111111111111',
	email: 'member@example.com',
	role: 'member'
};

export const viewerUser: MockUser = {
	id: '22222222-2222-2222-2222-222222222222',
	email: 'viewer@example.com',
	role: 'viewer'
};

const readyDocument = {
	id: '33333333-3333-3333-3333-333333333333',
	title: 'handbook.pdf',
	status: 'ready',
	mime_type: 'application/pdf',
	created_at: '2026-07-01T12:00:00Z',
	error_message: null,
	task_id: null
};

const searchChunk = {
	text: 'Employees receive 20 vacation days per year.',
	document_id: readyDocument.id,
	document_title: 'handbook.pdf',
	page_number: 3,
	chunk_index: 0,
	score: 0.91
};

function json(route: Route, status: number, body: unknown): Promise<void> {
	return route.fulfill({
		status,
		contentType: 'application/json',
		body: JSON.stringify(body)
	});
}

/** Intercept Marta API calls so e2e does not need a live backend. */
export async function mockApi(page: Page, user: MockUser = memberUser): Promise<void> {
	await page.route(`${API_BASE}/api/v1/**`, async (route) => {
		const request = route.request();
		const method = request.method();
		const path = new URL(request.url()).pathname;

		if (method === 'POST' && path === '/api/v1/auth/login') {
			const payload = request.postDataJSON() as { email?: string; password?: string };
			if (!payload.email || !payload.password) {
				return json(route, 422, { detail: 'Invalid credentials payload' });
			}
			if (payload.password === 'wrong') {
				return json(route, 401, { detail: 'Incorrect email or password' });
			}
			return json(route, 200, {
				access_token: `e2e-token-${user.role}`,
				token_type: 'bearer'
			});
		}

		if (method === 'GET' && path === '/api/v1/auth/me') {
			const auth = request.headers()['authorization'] ?? '';
			if (!auth.startsWith('Bearer ')) {
				return json(route, 401, { detail: 'Unauthorized' });
			}
			return json(route, 200, user);
		}

		if (method === 'GET' && path === '/api/v1/documents') {
			return json(route, 200, [readyDocument]);
		}

		if (method === 'GET' && path.startsWith('/api/v1/documents/')) {
			return json(route, 200, readyDocument);
		}

		if (method === 'POST' && path === '/api/v1/documents') {
			return json(route, 202, {
				...readyDocument,
				id: '44444444-4444-4444-4444-444444444444',
				title: 'uploaded.pdf',
				status: 'pending'
			});
		}

		if (method === 'POST' && path === '/api/v1/search') {
			const payload = request.postDataJSON() as { query?: string };
			return json(route, 200, {
				query: payload.query ?? '',
				chunks: [searchChunk]
			});
		}

		if (method === 'POST' && path === '/api/v1/chat/stream') {
			const sse = [
				'data: {"type":"token","content":"Hello ","citations":null}',
				'',
				'data: {"type":"token","content":"from Marta.","citations":null}',
				'',
				'data: {"type":"done","content":null,"citations":null}',
				'',
				''
			].join('\n');
			return route.fulfill({
				status: 200,
				headers: {
					'Content-Type': 'text/event-stream',
					'Cache-Control': 'no-cache'
				},
				body: sse
			});
		}

		return json(route, 404, { detail: `Unmocked ${method} ${path}` });
	});
}

export async function loginAs(page: Page, user: MockUser = memberUser): Promise<void> {
	await mockApi(page, user);
	await page.goto('/login');
	await page.getByLabel('Email').fill(user.email);
	await page.getByLabel('Password').fill('member123');
	await page.getByRole('button', { name: 'Sign in' }).click();
}
