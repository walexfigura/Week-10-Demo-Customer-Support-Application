import type { TicketStatus, UserRole } from '../api/types';

const STATUS_LABELS: Record<TicketStatus, string> = {
  open: 'Open',
  pending: 'Pending',
  resolved: 'Resolved',
};

const ROLE_LABELS: Record<UserRole, string> = {
  support_manager: 'Support Manager',
  support_agent: 'Support Agent',
};

export function formatStatus(status: TicketStatus): string {
  return STATUS_LABELS[status];
}

export function formatRole(role: UserRole): string {
  return ROLE_LABELS[role];
}

export function formatTicketId(id: number): string {
  return `#${id}`;
}

const dateFormatter = new Intl.DateTimeFormat('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
const dateTimeFormatter = new Intl.DateTimeFormat('en-US', {
  year: 'numeric',
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
});

export function formatDate(value: string): string {
  return dateFormatter.format(new Date(value));
}

export function formatDateTime(value: string): string {
  return dateTimeFormatter.format(new Date(value));
}
