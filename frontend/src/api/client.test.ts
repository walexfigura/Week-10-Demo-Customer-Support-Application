import { afterEach, describe, expect, it, vi } from 'vitest';

import {
  ApiError,
  apiRequest,
  apiRequestBlob,
  onUnauthorized,
  parseContentDispositionFilename,
  sessionToken,
} from './client';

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

function csvResponse(body: string, disposition?: string): Response {
  const headers: Record<string, string> = { 'Content-Type': 'text/csv; charset=utf-8' };
  if (disposition) headers['Content-Disposition'] = disposition;
  return new Response(body, { status: 200, headers });
}

describe('apiRequestBlob', () => {
  afterEach(() => {
    onUnauthorized(null);
    sessionToken.clear();
  });

  it('sends the bearer token as a header, never in the URL, and returns the blob and filename', async () => {
    sessionToken.set('secret-token-abc');
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValue(
        csvResponse('id,subject,status,created_at\r\n', 'attachment; filename="tickets-pending-20261209.csv"'),
      );

    const result = await apiRequestBlob('/tickets/export', {
      query: { status: 'pending' },
      accept: 'text/csv',
    });

    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe('/api/tickets/export?status=pending');
    expect(String(url)).not.toContain('secret-token-abc');
    expect(String(url)).not.toMatch(/token/i);
    const headers = init?.headers as Record<string, string>;
    expect(headers.Authorization).toBe('Bearer secret-token-abc');
    expect(headers.Accept).toBe('text/csv');
    expect(init?.method).toBe('GET');
    expect(init?.body).toBeUndefined();

    expect(result.filename).toBe('tickets-pending-20261209.csv');
    expect(await result.blob.text()).toBe('id,subject,status,created_at\r\n');
  });

  it('omits empty query values and returns a null filename without Content-Disposition', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(csvResponse('id\r\n'));

    const result = await apiRequestBlob('/tickets/export', { query: { status: undefined } });

    expect(fetchMock.mock.calls[0]![0]).toBe('/api/tickets/export');
    expect(result.filename).toBeNull();
  });

  it('maps a 403 JSON error to ApiError without touching the session', async () => {
    sessionToken.set('agent-token');
    const listener = vi.fn();
    onUnauthorized(listener);
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(403, { detail: 'You do not have permission to perform this action.' }),
    );

    const error = await apiRequestBlob('/tickets/export').catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 403, message: 'You do not have permission to perform this action.' });
    expect(sessionToken.get()).toBe('agent-token');
    expect(listener).not.toHaveBeenCalled();
  });

  it('clears the session and notifies listeners on 401 responses', async () => {
    sessionToken.set('expired-token');
    const listener = vi.fn();
    onUnauthorized(listener);
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(401, { detail: 'Session expired.' }));

    await expect(apiRequestBlob('/tickets/export')).rejects.toMatchObject({ status: 401 });
    expect(sessionToken.get()).toBeNull();
    expect(listener).toHaveBeenCalledOnce();
  });

  it('reports network failures as ApiError(0)', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'));

    await expect(apiRequestBlob('/tickets/export')).rejects.toMatchObject({
      status: 0,
      message: 'Unable to reach the server. Check your connection and try again.',
    });
  });
});

describe('parseContentDispositionFilename', () => {
  it.each([
    ['attachment; filename="tickets-all-20261209.csv"', 'tickets-all-20261209.csv'],
    ['attachment; filename=tickets-open-20261209.csv', 'tickets-open-20261209.csv'],
    ["attachment; filename*=UTF-8''tickets%20all.csv", 'tickets all.csv'],
    ['attachment', null],
    [null, null],
  ])('parses %s', (header, expected) => {
    expect(parseContentDispositionFilename(header)).toBe(expected);
  });
});
