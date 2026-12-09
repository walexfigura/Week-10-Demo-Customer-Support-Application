// TC-19 / TC-20 (AC-13): blob downloads go through the shared API client conventions.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError, apiRequestBlob, onUnauthorized, sessionToken } from '../api/client';
import { ticketsApi } from '../api/tickets';

const CSV_BODY = 'id,subject,status,created_at\r\n1,Hello,open,2026-09-01T09:00:00Z\r\n';

function csvResponse(headers: Record<string, string> = {}): Response {
  return new Response(CSV_BODY, {
    status: 200,
    headers: { 'Content-Type': 'text/csv; charset=utf-8', ...headers },
  });
}

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

function headerValue(init: RequestInit | undefined, name: string): string | null {
  const headers = init?.headers;
  if (!headers) return null;
  if (headers instanceof Headers) return headers.get(name);
  if (Array.isArray(headers)) {
    const entry = headers.find(([key]) => key.toLowerCase() === name.toLowerCase());
    return entry ? (entry[1] ?? null) : null;
  }
  const record = headers as Record<string, string>;
  const key = Object.keys(record).find((k) => k.toLowerCase() === name.toLowerCase());
  return key ? (record[key] ?? null) : null;
}

function urlOf(input: unknown): string {
  if (typeof input === 'string') return input;
  if (input instanceof URL) return input.toString();
  if (input instanceof Request) return input.url;
  return String(input);
}

describe('apiRequestBlob / ticketsApi.exportCsv', () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    onUnauthorized(null);
    sessionToken.clear();
  });

  it('sends the bearer token in the header, never in the URL', async () => {
    sessionToken.set('tok');
    fetchMock.mockResolvedValue(
      csvResponse({ 'Content-Disposition': 'attachment; filename="tickets-open-20261209.csv"' }),
    );

    const result = await ticketsApi.exportCsv('open');

    expect(fetchMock).toHaveBeenCalledOnce();
    const [input, init] = fetchMock.mock.calls[0] as [unknown, RequestInit | undefined];
    const url = urlOf(input);
    expect(url).toBe('/api/tickets/export?status=open');
    expect(url).not.toContain('tok');
    expect(url.toLowerCase()).not.toContain('token');
    expect(headerValue(init, 'Authorization')).toBe('Bearer tok');
    expect(headerValue(init, 'Accept')).toBe('text/csv');
    expect(init?.method ?? 'GET').toBe('GET');

    // Duck-typed: Node's fetch Blob and jsdom's global Blob are different realms.
    expect(typeof result.blob.text).toBe('function');
    expect(result.blob.type).toBe('text/csv;charset=utf-8');
    expect(await result.blob.text()).toBe(CSV_BODY);
    expect(result.filename).toBe('tickets-open-20261209.csv');
  });

  it('returns a null filename when Content-Disposition is missing', async () => {
    sessionToken.set('tok');
    fetchMock.mockResolvedValue(csvResponse());

    const result = await ticketsApi.exportCsv('pending');

    expect(result.filename).toBeNull();
    expect(await result.blob.text()).toBe(CSV_BODY);
  });

  it('sends no status parameter when no status is given', async () => {
    sessionToken.set('tok');
    fetchMock.mockResolvedValue(csvResponse());

    await ticketsApi.exportCsv();

    const url = urlOf(fetchMock.mock.calls[0]![0]);
    expect(url).toBe('/api/tickets/export');
    expect(url).not.toContain('status');
  });

  it('apiRequestBlob works directly with query and accept options', async () => {
    sessionToken.set('tok');
    fetchMock.mockResolvedValue(csvResponse({ 'Content-Disposition': 'attachment; filename="x.csv"' }));

    const result = await apiRequestBlob('/tickets/export', { query: { status: 'resolved' }, accept: 'text/csv' });

    expect(urlOf(fetchMock.mock.calls[0]![0])).toBe('/api/tickets/export?status=resolved');
    expect(result.filename).toBe('x.csv');
  });

  it('clears the session and notifies the listener on 401', async () => {
    sessionToken.set('expired-token');
    const listener = vi.fn();
    onUnauthorized(listener);
    fetchMock.mockResolvedValue(jsonResponse(401, { detail: 'Session expired.' }));

    const error = await ticketsApi.exportCsv('open').catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(401);
    expect(sessionToken.get()).toBeNull();
    expect(listener).toHaveBeenCalledOnce();
  });

  it('maps 403 detail to an ApiError and keeps the token', async () => {
    sessionToken.set('tok');
    const listener = vi.fn();
    onUnauthorized(listener);
    fetchMock.mockResolvedValue(jsonResponse(403, { detail: 'You do not have permission to perform this action.' }));

    const error = await ticketsApi.exportCsv().catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 403, message: 'You do not have permission to perform this action.' });
    expect(sessionToken.get()).toBe('tok');
    expect(listener).not.toHaveBeenCalled();
  });

  it('maps network failures to ApiError status 0', async () => {
    sessionToken.set('tok');
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));

    const error = await ticketsApi.exportCsv('open').catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(0);
    expect((error as ApiError).message).toBeTruthy();
  });
});
