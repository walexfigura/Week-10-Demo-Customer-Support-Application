import { apiRequest } from './client';
import type { CurrentUser, LoginResponse } from './types';

export const authApi = {
  login: (email: string, password: string) =>
    apiRequest<LoginResponse>('/auth/login', { method: 'POST', body: { email, password } }),
  logout: () => apiRequest<void>('/auth/logout', { method: 'POST' }),
  me: () => apiRequest<CurrentUser>('/auth/me'),
};
