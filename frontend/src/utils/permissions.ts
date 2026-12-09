import type { CurrentUser } from '../api/types';

/** UI-only hint; the backend enforces the tickets:export permission. */
export function canExportTickets(user: Pick<CurrentUser, 'role'>): boolean {
  return user.role === 'support_manager';
}
