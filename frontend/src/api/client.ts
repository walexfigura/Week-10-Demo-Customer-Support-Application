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

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, query, signal } = options;
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== '') params.set(key, value);
  }
  const queryString = params.toString();
  const url = `${API_BASE_URL}${path}${queryString ? `?${queryString}` : ''}`;

  const headers: Record<string, string> = { Accept: 'application/json' };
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

  if (response.status === 204) return undefined as T;

  const responseBody: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = parseErrorBody(response.status, responseBody);
    if (response.status === 401 && token) {
      sessionToken.clear();
      unauthorizedListener?.();
    }
    throw error;
  }
  return responseBody as T;
}
