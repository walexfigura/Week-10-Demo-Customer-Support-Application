import { expect, test } from '@playwright/test';

import { accounts, signIn } from './helpers';

const ORG_A_SUBJECTS = ['Unable to update account', 'Question about invoice', 'Password reset issue'];
const ORG_B_SUBJECTS = ['Subscription question', 'Billing support request', 'Account access problem'];

test.describe('Support Console', () => {
  test('Organization A user can sign in, filter, create, update and sign out', async ({ page }) => {
    await test.step('sign in as Organization A support manager', async () => {
      await signIn(page, accounts.orgAManager.email);
      await expect(page.getByTestId('account-summary')).toContainText('Alder Labs');
      await expect(page.getByTestId('account-summary')).toContainText('Support Manager');
    });

    await test.step('view Organization A tickets only', async () => {
      for (const subject of ORG_A_SUBJECTS) {
        await expect(page.getByRole('link', { name: subject, exact: true })).toBeVisible();
      }
      for (const subject of ORG_B_SUBJECTS) {
        await expect(page.getByRole('link', { name: subject, exact: true })).toHaveCount(0);
      }
    });

    await test.step('support manager sees the Export CSV control', async () => {
      await expect(page.getByRole('button', { name: 'Export CSV' })).toBeVisible();
    });

    await test.step('filter tickets by each status', async () => {
      const total = await page.getByTestId('ticket-row').count();
      let filteredTotal = 0;
      for (const [value, label] of [
        ['open', 'Open'],
        ['pending', 'Pending'],
        ['resolved', 'Resolved'],
      ] as const) {
        await page.getByLabel('Status', { exact: true }).selectOption(value);
        await expect(page).toHaveURL(new RegExp(`status=${value}`));
        const statuses = page.getByTestId('ticket-status');
        await expect(statuses.first()).toHaveText(label);
        const texts = await statuses.allTextContents();
        expect(texts.length).toBeGreaterThan(0);
        expect(new Set(texts)).toEqual(new Set([label]));
        filteredTotal += texts.length;
      }
      expect(filteredTotal).toBe(total);
      await page.getByLabel('Status', { exact: true }).selectOption('');
      await expect(page.getByTestId('ticket-row')).toHaveCount(total);
    });

    const subject = `E2E printer offline ${Date.now()}`;
    await test.step('create a ticket', async () => {
      await page.getByRole('link', { name: 'New ticket' }).first().click();
      await page.getByRole('button', { name: 'Create ticket' }).click();
      await expect(page.getByText('Subject is required.')).toBeVisible();

      await page.getByLabel('Subject').fill(subject);
      await page.getByLabel('Description').fill('The office printer shows as offline for all users.');
      await page.getByLabel('Customer name').fill('E2E Customer');
      await page.getByLabel('Customer email').fill('e2e.customer@customer-a.example');
      await page.getByLabel('Assigned to').selectOption({ label: 'Alex Rivera (Support Agent)' });
      await page.getByRole('button', { name: 'Create ticket' }).click();

      await expect(page.getByRole('heading', { name: subject })).toBeVisible();
      await expect(page.getByTestId('ticket-detail-status')).toHaveText('Open');
    });

    await test.step('open ticket details, update status and add a note', async () => {
      await page.getByLabel('New status').selectOption('pending');
      await page.getByRole('button', { name: 'Update status' }).click();
      await expect(page.getByText('Status updated to Pending.')).toBeVisible();
      await expect(page.getByTestId('ticket-detail-status')).toHaveText('Pending');

      await page.getByLabel('Add a note').fill('Asked the customer to restart the print server.');
      await page.getByRole('button', { name: 'Add note' }).click();
      await expect(page.getByText('Asked the customer to restart the print server.')).toBeVisible();

      await page.getByRole('link', { name: '← Back to tickets' }).click();
      await expect(page).toHaveURL(/\/tickets$/);
      await page.getByLabel('Status', { exact: true }).selectOption('pending');
      await expect(page.getByRole('link', { name: subject })).toBeVisible();
    });

    await test.step('open an existing seeded ticket', async () => {
      await page.getByLabel('Status', { exact: true }).selectOption('');
      await page.getByRole('link', { name: 'Unable to update account', exact: true }).click();
      await expect(page.getByRole('heading', { name: 'Unable to update account' })).toBeVisible();
      await expect(page.getByText('Reproduced on staging with a large profile photo.', { exact: false })).toBeVisible();
    });

    await test.step('sign out', async () => {
      await page.getByRole('button', { name: 'Sign out' }).click();
      await expect(page).toHaveURL(/\/login$/);
      await page.goto('/tickets');
      await expect(page).toHaveURL(/\/login$/);
    });
  });

  test('Organization B user sees only Organization B tickets', async ({ page }) => {
    await signIn(page, accounts.orgBAgent.email);
    await expect(page.getByTestId('account-summary')).toContainText('Birch Outfitters');
    await expect(page.getByTestId('account-summary')).toContainText('Support Agent');

    for (const subject of ORG_B_SUBJECTS) {
      await expect(page.getByRole('link', { name: subject, exact: true })).toBeVisible();
    }
    for (const subject of ORG_A_SUBJECTS) {
      await expect(page.getByRole('link', { name: subject, exact: true })).toHaveCount(0);
    }
    await expect(page.getByRole('link', { name: /E2E printer offline/ })).toHaveCount(0);
    await expect(page.getByRole('button', { name: /export/i })).toHaveCount(0);
  });

  test('invalid credentials show an error', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel('Email').fill(accounts.orgAManager.email);
    await page.getByLabel('Password').fill('not-the-password');
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page.getByRole('alert')).toHaveText('Invalid email or password.');
  });
});
