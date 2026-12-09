import type { CurrentUser, TicketDetail, TicketSummary, UserSummary } from '../api/types';

export const managerUser: CurrentUser = {
  id: 1,
  display_name: 'Maya Chen',
  email: 'maya.manager@alder.example',
  role: 'support_manager',
  organization: { id: 1, name: 'Alder Labs' },
};

export const agentUser: CurrentUser = {
  id: 2,
  display_name: 'Alex Rivera',
  email: 'alex.agent@alder.example',
  role: 'support_agent',
  organization: { id: 1, name: 'Alder Labs' },
};

export const agentSummary: UserSummary = {
  id: 2,
  display_name: 'Alex Rivera',
  email: 'alex.agent@alder.example',
  role: 'support_agent',
};

export function makeTicket(overrides: Partial<TicketDetail> = {}): TicketDetail {
  return {
    id: 1,
    organization_id: 1,
    subject: 'Unable to update account',
    description: 'Saving account settings never finishes.',
    customer_name: 'Jordan Pike',
    customer_email: 'jordan.pike@customer-a.example',
    status: 'open',
    assigned_user: agentSummary,
    created_at: '2026-09-01T09:00:00Z',
    updated_at: '2026-09-01T14:00:00Z',
    ...overrides,
  };
}

export const sampleTickets: TicketSummary[] = [
  makeTicket({ id: 1, subject: 'Unable to update account', status: 'open' }),
  makeTicket({ id: 2, subject: 'Question about invoice', status: 'pending', assigned_user: null }),
  makeTicket({ id: 3, subject: 'Password reset issue', status: 'resolved' }),
];
