import { expect, test } from '@playwright/test';
import { loginAs, memberUser } from './helpers';

test('chat streams mocked SSE tokens', async ({ page }) => {
	await loginAs(page, memberUser);
	await expect(page).toHaveURL(/\/chat/);

	await page.getByPlaceholder('Ask about your documents').fill('What is the vacation policy?');
	await page.getByRole('button', { name: 'Send' }).click();

	await expect(page.getByText('What is the vacation policy?')).toBeVisible();
	await expect(page.getByText('Hello from Marta.')).toBeVisible();
});
