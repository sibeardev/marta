import { expect, test } from '@playwright/test';
import { loginAs, memberUser } from './helpers';

test('search returns mocked chunks', async ({ page }) => {
	await loginAs(page, memberUser);
	await page.getByRole('navigation', { name: 'Main' }).getByText('Search').click();
	await expect(page).toHaveURL(/\/search/);

	await page.getByLabel('Query').fill('vacation');
	await page.getByRole('button', { name: 'Search' }).click();

	await expect(page.getByText('1 chunk for “vacation”')).toBeVisible();
	await expect(page.getByText('Employees receive 20 vacation days per year.')).toBeVisible();
	await expect(page.getByText('handbook.pdf')).toBeVisible();
});
