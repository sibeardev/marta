import { expect, test } from '@playwright/test';
import { loginAs, memberUser } from './helpers';

test('documents page lists mocked PDFs for member', async ({ page }) => {
	await loginAs(page, memberUser);
	await page.getByRole('navigation', { name: 'Main' }).getByText('Documents').click();
	await expect(page).toHaveURL(/\/documents/);
	await expect(page.getByRole('heading', { name: 'Documents' })).toBeVisible();
	await expect(page.getByText('handbook.pdf')).toBeVisible();
	await expect(page.getByText('ready', { exact: false }).first()).toBeVisible();
	await expect(page.getByLabel('PDF upload')).toBeVisible();
});
