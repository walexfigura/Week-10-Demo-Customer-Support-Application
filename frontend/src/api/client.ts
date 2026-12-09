// Shared HTTP client: adds the session token, parses JSON and normalizes errors.

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');
const TOKEN_STORAGE_KEY = 'support-console.session-token';

export class ApiError extends Error {
  readonly status: number;
  readonly fieldErrors: Record<string, string>;

  constructor(status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

type UnauthorizedListener = () => void;
let unauthorizedListener: UnauthorizedListener | null = null;

export function onUnauthorized(listener: UnauthorizedListener | null): void {
  unauthorizedListener = listener;
}

export const sessionToken = {
  get: (): string | null => sessionStorage.getItem(TOKEN_STORAGE_KEY),
  set: (token: string): void => sessionStorage.setItem(TOKEN_STORAGE_KEY, token),
  clear: (): void => sessionStorage.removeItem(TOKEN_STORAGE_KEY),
};

interface ValidationIssue {
  loc?: (string | number)[];
  msg?: string;
}

function parseErrorBody(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === 'string') {
    return new ApiError(status, detail);
  }
  if (Array.isArray(detail)) {
    const fieldErrors: Record<string, string> = {};
    for (const issue of detail as ValidationIssue[]) {
      const field = issue.loc?.filter((part) => part !== 'body').join('.') || 'request';
      if (!fieldErrors[field]) {
        fieldErrors[field] = (issue.msg ?? 'Invalid value').replace(/^Value error, /, '');
      }
    }
    return new ApiError(status, 'Please correct the highlighted fields.', fieldErrors);
  }
  return new ApiError(status, `Request failed with status ${status}.`);
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH';
  body?: unknown;
  query?: Record<string, string | undefined>;
  signal?: AbortSignal;
}

export interface BlobResponse {
  blob: Blob;
  filename: string | null;
}

export type BlobRequestOptions = Omit<RequestOptions, 'body' | 'method'> & { accept?: string };

function buildUrl(path: string, query: RequestOptions['query']): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== '') params.set(key, value);
  }
  const queryString = params.toString();
  return `${API_BASE_URL}${path}${queryString ? `?${queryString}` : ''}`;
}

interface SendOptions extends RequestOptions {
  accept: string;
}

/**
 * Shared request pipeline: builds the URL, sends the bearer token as a header (never in the URL),
 * maps network failures to ApiError(0) and non-OK responses to ApiError, including 401 handling.
 * Returns the successful Response for the caller to read.
 */
async function sendRequest(path: string, options: SendOptions): Promise<Response> {
  const { method = 'GET', body, query, signal, accept } = options;
  const url = buildUrl(path, query);

  const headers: Record<string, string> = { Accept: accept };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = sessionToken.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError(0, 'Unable to reach the server. Check your connection and try again.');
  }

  if (!response.ok) {
    const responseBody: unknown = await response.json().catch(() => null);
    const error = parseErrorBody(response.status, responseBody);
    if (response.status === 401 && token) {
      sessionToken.clear();
      unauthorizedListener?.();
    }
    throw error;
  }
  return response;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await sendRequest(path, { ...options, accept: 'application/json' });
  if (response.status === 204) return undefined as T;
  const responseBody: unknown = await response.json().catch(() => null);
  return responseBody as T;
}

/** Extracts the filename from a Content-Disposition header, or null when absent. */
export function parseContentDispositionFilename(header: string | null): string | null {
  if (!header) return null;
  const extended = /filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)/.exec(header);
  if (extended?.[1]) {
    try {
      return decodeURIComponent(extended[1].trim());
    } catch {
      // fall through to the plain filename parameter
    }
  }
  const quoted = /filename\s*=\s*"((?:[^"\\]|\\.)*)"/i.exec(header);
  if (quoted?.[1]) return quoted[1].replace(/\\(.)/g, '$1');
  const plain = /filename\s*=\s*([^;\s]+)/i.exec(header);
  if (plain?.[1]) return plain[1];
  return null;
}

export async function apiRequestBlob(path: string, options: BlobRequestOptions = {}): Promise<BlobResponse> {
  const { accept = '*/*', query, signal } = options;
  const response = await sendRequest(path, { method: 'GET', query, signal, accept });
  const blob = await response.blob();
  return { blob, filename: parseContentDispositionFilename(response.headers.get('Content-Disposition')) };
}
