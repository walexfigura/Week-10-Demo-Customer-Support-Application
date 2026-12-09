import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError, apiRequest, onUnauthorized, sessionToken } from './client';

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

describe('apiRequest', () => {
  afterEach(() => {
    onUnauthorized(null);
  });

  it('sends the session token and query parameters', async () => {
    sessionToken.set('token-123');
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(200, [{ id: 1 }]));

    const result = await apiRequest('/tickets', { query: { status: 'open', empty: undefined } });

    expect(result).toEqual([{ id: 1 }]);
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe('/api/tickets?status=open');
    expect((init?.headers as Record<string, string>).Authorization).toBe('Bearer token-123');
  });

  it('serializes JSON request bodies', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(201, { id: 5 }));

    await apiRequest('/tickets', { method: 'POST', body: { subject: 'Hello' } });

    const [, init] = fetchMock.mock.calls[0]!;
    expect(init?.method).toBe('POST');
    expect(init?.body).toBe('{"subject":"Hello"}');
    expect((init?.headers as Record<string, string>)['Content-Type']).toBe('application/json');
  });

  it('turns string error details into ApiError messages', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(404, { detail: 'Ticket not found.' }));

    await expect(apiRequest('/tickets/99')).rejects.toMatchObject({ status: 404, message: 'Ticket not found.' });
  });

  it('maps validation errors to field errors', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(422, {
        detail: [
          { loc: ['body', 'subject'], msg: 'String should have at least 1 character' },
          { loc: ['body'], msg: 'Value error, At least one field must be provided.' },
        ],
      }),
    );

    const error = await apiRequest('/tickets', { method: 'POST', body: {} }).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).fieldErrors).toEqual({
      subject: 'String should have at least 1 character',
      request: 'At least one field must be provided.',
    });
  });

  it('reports network failures with a friendly message', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'));

    await expect(apiRequest('/tickets')).rejects.toMatchObject({
      status: 0,
      message: 'Unable to reach the server. Check your connection and try again.',
    });
  });

  it('clears the session and notifies listeners on 401 responses', async () => {
    sessionToken.set('expired-token');
    const listener = vi.fn();
    onUnauthorized(listener);
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(401, { detail: 'Session expired.' }));

    await expect(apiRequest('/tickets')).rejects.toMatchObject({ status: 401 });
    expect(sessionToken.get()).toBeNull();
    expect(listener).toHaveBeenCalledOnce();
  });

  it('returns undefined for 204 responses', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(null, { status: 204 }));
    await expect(apiRequest('/auth/logout', { method: 'POST' })).resolves.toBeUndefined();
  });
});
