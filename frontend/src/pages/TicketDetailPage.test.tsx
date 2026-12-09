import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError } from '../api/client';
import { ticketsApi } from '../api/tickets';
import { makeTicket } from '../test/fixtures';
import { renderRoute } from '../test/render';
import { TicketDetailPage } from './TicketDetailPage';

function renderDetail() {
  return renderRoute('/tickets/:ticketId', <TicketDetailPage />, '/tickets/1');
}

describe('TicketDetailPage', () => {
  beforeEach(() => {
    vi.spyOn(ticketsApi, 'get').mockResolvedValue(makeTicket());
    vi.spyOn(ticketsApi, 'listNotes').mockResolvedValue([]);
    vi.spyOn(ticketsApi, 'update');
    vi.spyOn(ticketsApi, 'addNote');
  });

  it('renders the ticket details', async () => {
    renderDetail();

    expect(await screen.findByRole('heading', { name: 'Unable to update account' })).toBeInTheDocument();
    expect(screen.getByText('Saving account settings never finishes.')).toBeInTheDocument();
    expect(screen.getByTestId('ticket-detail-status')).toHaveTextContent('Open');
    expect(screen.getByText('jordan.pike@customer-a.example')).toBeInTheDocument();
    expect(await screen.findByText('No internal notes yet.')).toBeInTheDocument();
    expect(ticketsApi.get).toHaveBeenCalledWith(1, expect.any(AbortSignal));
  });

  it('updates the ticket status', async () => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.update).mockResolvedValue(
      makeTicket({ status: 'resolved', updated_at: '2026-09-02T10:00:00Z' }),
    );
    renderDetail();
    await screen.findByRole('heading', { name: 'Unable to update account' });

    const updateButton = screen.getByRole('button', { name: 'Update status' });
    expect(updateButton).toBeDisabled();

    await user.selectOptions(screen.getByLabelText('New status'), 'resolved');
    await user.click(updateButton);

    expect(ticketsApi.update).toHaveBeenCalledWith(1, { status: 'resolved' });
    expect(await screen.findByText('Status updated to Resolved.')).toBeInTheDocument();
    expect(screen.getByTestId('ticket-detail-status')).toHaveTextContent('Resolved');
  });

  it('shows an error when the status update fails', async () => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.update).mockRejectedValue(new ApiError(404, 'Ticket not found.'));
    renderDetail();
    await screen.findByRole('heading', { name: 'Unable to update account' });

    await user.selectOptions(screen.getByLabelText('New status'), 'pending');
    await user.click(screen.getByRole('button', { name: 'Update status' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Ticket not found.');
    expect(screen.getByTestId('ticket-detail-status')).toHaveTextContent('Open');
  });

  it('shows an error when the ticket cannot be loaded', async () => {
    vi.mocked(ticketsApi.get).mockRejectedValue(new ApiError(404, 'Ticket not found.'));
    renderDetail();
    expect(await screen.findByRole('alert')).toHaveTextContent('Ticket not found.');
  });

  it('adds an internal note', async () => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.addNote).mockResolvedValue({
      id: 10,
      ticket_id: 1,
      content: 'Called the customer.',
      author: { id: 1, display_name: 'Maya Chen', email: 'maya.manager@alder.example', role: 'support_manager' },
      created_at: '2026-09-02T10:00:00Z',
    });
    renderDetail();
    await screen.findByText('No internal notes yet.');

    await user.click(screen.getByRole('button', { name: 'Add note' }));
    expect(screen.getByText('Note cannot be empty.')).toBeInTheDocument();
    expect(ticketsApi.addNote).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText('Add a note'), 'Called the customer.');
    await user.click(screen.getByRole('button', { name: 'Add note' }));

    expect(ticketsApi.addNote).toHaveBeenCalledWith(1, 'Called the customer.');
    expect(await screen.findByText('Called the customer.')).toBeInTheDocument();
    expect(screen.getByLabelText('Add a note')).toHaveValue('');
  });
});
