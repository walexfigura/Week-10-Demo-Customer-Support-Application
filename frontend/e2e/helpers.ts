import { expect, type APIRequestContext, type Page } from '@playwright/test';

import { backendUrl } from './environment';

export const DEMO_PASSWORD = 'SupportDemo!2026';

export const accounts = {
  orgAManager: { email: 'maya.manager@alder.example', name: 'Maya Chen', organization: 'Alder Labs' },
  orgAAgent: { email: 'alex.agent@alder.example', name: 'Alex Rivera', organization: 'Alder Labs' },
  orgBManager: { email: 'morgan.manager@birch.example', name: 'Morgan Ellis', organization: 'Birch Outfitters' },
  orgBAgent: { email: 'avery.agent@birch.example', name: 'Avery Patel', organization: 'Birch Outfitters' },
} as const;

export async function signIn(page: Page, email: string) {
  await page.goto('/login');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(DEMO_PASSWORD);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page).toHaveURL(/\/tickets$/);
  await expect(page.getByTestId('ticket-row').first()).toBeVisible();
}

export async function apiToken(request: APIRequestContext, email: string): Promise<string> {
  const response = await request.post(`${backendUrl}/api/auth/login`, {
    data: { email, password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
  return (await response.json()).access_token as string;
}

export function bearer(token: string) {
  return { Authorization: `Bearer ${token}` };
}
