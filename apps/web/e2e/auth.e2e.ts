import { expect, test } from '@playwright/test';
import { loginAs, memberUser, mockApi, viewerUser } from './helpers';

test('login failure shows error', async ({ page }) => {
	await mockApi(page, memberUser);
	await page.goto('/login');
	await page.getByLabel('Email').fill(memberUser.email);
	await page.getByLabel('Password').fill('wrong');
	await page.getByRole('button', { name: 'Sign in' }).click();
	await expect(page.getByText('Incorrect email or password')).toBeVisible();
	await expect(page).toHaveURL(/\/login/);
});

test('member login redirects to chat', async ({ page }) => {
	await loginAs(page, memberUser);
	await expect(page).toHaveURL(/\/chat/);
	await expect(page.getByRole('heading', { name: 'Chat' })).toBeVisible();
	await expect(page.getByRole('navigation', { name: 'Main' }).getByText('Chat')).toBeVisible();
});

test('viewer login redirects to documents and hides chat nav', async ({ page }) => {
	await loginAs(page, viewerUser);
	await expect(page).toHaveURL(/\/documents/);
	await expect(page.getByRole('heading', { name: 'Documents' })).toBeVisible();
	await expect(page.getByRole('navigation', { name: 'Main' }).getByText('Chat')).toHaveCount(0);
});
