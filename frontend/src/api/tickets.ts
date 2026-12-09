import { apiRequest, apiRequestBlob } from './client';
import type {
  InternalNote,
  TicketDetail,
  TicketInput,
  TicketStatus,
  TicketSummary,
  TicketUpdate,
  UserSummary,
} from './types';

export const ticketsApi = {
  list: (status?: TicketStatus, signal?: AbortSignal) =>
    apiRequest<TicketSummary[]>('/tickets', { query: { status }, signal }),
  get: (id: number, signal?: AbortSignal) => apiRequest<TicketDetail>(`/tickets/${id}`, { signal }),
  create: (input: TicketInput) => apiRequest<TicketDetail>('/tickets', { method: 'POST', body: input }),
  update: (id: number, changes: TicketUpdate) =>
    apiRequest<TicketDetail>(`/tickets/${id}`, { method: 'PATCH', body: changes }),
  listNotes: (ticketId: number, signal?: AbortSignal) =>
    apiRequest<InternalNote[]>(`/tickets/${ticketId}/notes`, { signal }),
  addNote: (ticketId: number, content: string) =>
    apiRequest<InternalNote>(`/tickets/${ticketId}/notes`, { method: 'POST', body: { content } }),
  exportCsv: (status?: TicketStatus) => apiRequestBlob('/tickets/export', { query: { status }, accept: 'text/csv' }),
};

export const usersApi = {
  listOrganizationUsers: (signal?: AbortSignal) => apiRequest<UserSummary[]>('/users', { signal }),
};
