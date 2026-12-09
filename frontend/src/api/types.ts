// Types mirroring the backend API response and request schemas.

export const TICKET_STATUSES = ['open', 'pending', 'resolved'] as const;
export type TicketStatus = (typeof TICKET_STATUSES)[number];

export type UserRole = 'support_manager' | 'support_agent';

export interface OrganizationSummary {
  id: number;
  name: string;
}

export interface UserSummary {
  id: number;
  display_name: string;
  email: string;
  role: UserRole;
}

export interface CurrentUser extends UserSummary {
  organization: OrganizationSummary;
}

export interface LoginResponse {
  access_token: string;
  token_type: 'bearer';
  expires_at: string;
  user: CurrentUser;
}

export interface TicketSummary {
  id: number;
  subject: string;
  status: TicketStatus;
  customer_name: string;
  assigned_user: UserSummary | null;
  created_at: string;
  updated_at: string;
}

export interface TicketDetail extends TicketSummary {
  organization_id: number;
  description: string;
  customer_email: string;
}

export interface TicketInput {
  subject: string;
  description: string;
  customer_name: string;
  customer_email: string;
  status: TicketStatus;
  assigned_user_id: number | null;
}

export type TicketUpdate = Partial<TicketInput>;

export interface InternalNote {
  id: number;
  ticket_id: number;
  content: string;
  author: UserSummary;
  created_at: string;
}
