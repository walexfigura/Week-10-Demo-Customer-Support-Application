import { expect, test } from '@playwright/test';

import { backendUrl } from './environment';
import { accounts, apiToken, bearer } from './helpers';

test.describe('API cross-organization authorization', () => {
  test('Organization B cannot read or modify Organization A tickets or notes', async ({ request }) => {
    const orgAToken = await apiToken(request, accounts.orgAManager.email);
    const orgBToken = await apiToken(request, accounts.orgBManager.email);

    const orgATickets = await (
      await request.get(`${backendUrl}/api/tickets`, { headers: bearer(orgAToken) })
    ).json();
    const orgBTickets = await (
      await request.get(`${backendUrl}/api/tickets`, { headers: bearer(orgBToken) })
    ).json();
    const orgAIds = new Set<number>(orgATickets.map((ticket: { id: number }) => ticket.id));
    const orgBIds = new Set<number>(orgBTickets.map((ticket: { id: number }) => ticket.id));
    expect(orgAIds.size).toBeGreaterThan(0);
    expect([...orgBIds].some((id) => orgAIds.has(id))).toBe(false);

    const target = orgATickets[0] as { id: number; status: string };
    const orgB = { headers: bearer(orgBToken) };

    expect((await request.get(`${backendUrl}/api/tickets/${target.id}`, orgB)).status()).toBe(404);
    expect(
      (
        await request.patch(`${backendUrl}/api/tickets/${target.id}`, {
          ...orgB,
          data: { status: target.status === 'resolved' ? 'open' : 'resolved' },
        })
      ).status(),
    ).toBe(404);
    expect((await request.get(`${backendUrl}/api/tickets/${target.id}/notes`, orgB)).status()).toBe(404);
    expect(
      (
        await request.post(`${backendUrl}/api/tickets/${target.id}/notes`, {
          ...orgB,
          data: { content: 'Cross-organization note attempt' },
        })
      ).status(),
    ).toBe(404);

    for (const status of ['open', 'pending', 'resolved']) {
      const filtered = await (
        await request.get(`${backendUrl}/api/tickets?status=${status}`, orgB)
      ).json();
      expect(filtered.every((ticket: { id: number }) => !orgAIds.has(ticket.id))).toBe(true);
    }

    const unchanged = await (
      await request.get(`${backendUrl}/api/tickets/${target.id}`, { headers: bearer(orgAToken) })
    ).json();
    expect(unchanged.status).toBe(target.status);
  });

  test('a client cannot move a ticket to another organization', async ({ request }) => {
    const token = await apiToken(request, accounts.orgAAgent.email);
    const headers = bearer(token);
    const [summary] = await (await request.get(`${backendUrl}/api/tickets`, { headers })).json();
    const before = await (await request.get(`${backendUrl}/api/tickets/${summary.id}`, { headers })).json();

    const response = await request.patch(`${backendUrl}/api/tickets/${summary.id}`, {
      headers,
      data: { organization_id: before.organization_id + 1 },
    });

    expect(response.status()).toBe(422);
    const after = await (await request.get(`${backendUrl}/api/tickets/${summary.id}`, { headers })).json();
    expect(after.organization_id).toBe(before.organization_id);
  });

  test('unauthenticated API requests are rejected', async ({ request }) => {
    expect((await request.get(`${backendUrl}/api/tickets`)).status()).toBe(401);
    expect((await request.get(`${backendUrl}/api/tickets`, { headers: bearer('forged-token') })).status()).toBe(401);
  });
});
