import path from 'node:path';

import { expect, test } from '@playwright/test';

import { e2eEnvironment } from './environment';
import { accounts, signIn } from './helpers';

const outputDir = path.resolve(e2eEnvironment.frontendDir, '..', 'docs', 'screenshots');
const shot = (name: string) => ({ path: path.join(outputDir, name), fullPage: true });

test('capture documentation screenshots', async ({ page }) => {
  await page.goto('/login');
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
  await page.screenshot(shot('01-login.png'));

  await signIn(page, accounts.orgAManager.email);
  await page.screenshot(shot('02-organization-a-dashboard.png'));

  await page.getByLabel('Status', { exact: true }).selectOption('pending');
  await expect(page.getByTestId('ticket-status').first()).toHaveText('Pending');
  await page.screenshot(shot('03-status-filter-pending.png'));

  await page.getByLabel('Status', { exact: true }).selectOption('');
  await page.getByRole('link', { name: 'Unable to update account', exact: true }).click();
  await expect(page.getByText('Reproduced on staging', { exact: false })).toBeVisible();
  await page.screenshot(shot('04-ticket-details.png'));

  await page.getByRole('button', { name: 'Sign out' }).click();
  await signIn(page, accounts.orgBManager.email);
  await page.screenshot(shot('05-organization-b-dashboard.png'));
});
