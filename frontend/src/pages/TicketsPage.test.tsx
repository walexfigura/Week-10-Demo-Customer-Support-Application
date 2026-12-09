import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError } from '../api/client';
import { ticketsApi } from '../api/tickets';
import { managerUser, sampleTickets } from '../test/fixtures';
import { renderRoute } from '../test/render';
import { TicketsPage } from './TicketsPage';

vi.mock('../auth/useAuth', () => ({ useCurrentUser: () => managerUser }));

describe('TicketsPage', () => {
  beforeEach(() => {
    vi.spyOn(ticketsApi, 'list');
  });

  it('shows a loading state and then the organization tickets', async () => {
    vi.mocked(ticketsApi.list).mockResolvedValue(sampleTickets);

    renderRoute('/tickets', <TicketsPage />);

    expect(screen.getByRole('status')).toHaveTextContent('Loading tickets');
    expect(await screen.findAllByTestId('ticket-row')).toHaveLength(3);
    expect(screen.queryByText('Loading tickets…')).not.toBeInTheDocument();
    expect(screen.getByText(/Alder Labs · Signed in as Support Manager/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'New ticket' })).toHaveAttribute('href', '/tickets/new');
    expect(ticketsApi.list).toHaveBeenCalledWith(undefined, expect.any(AbortSignal));
  });

  it('shows an empty state when there are no tickets', async () => {
    vi.mocked(ticketsApi.list).mockResolvedValue([]);

    renderRoute('/tickets', <TicketsPage />);

    expect(await screen.findByText('No tickets yet.')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('requests filtered tickets when the status filter changes', async () => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.list).mockImplementation(async (status) =>
      sampleTickets.filter((ticket) => !status || ticket.status === status),
    );

    renderRoute('/tickets', <TicketsPage />);
    await screen.findAllByTestId('ticket-row');

    await user.selectOptions(screen.getByLabelText('Status'), 'pending');

    await waitFor(() => expect(ticketsApi.list).toHaveBeenLastCalledWith('pending', expect.any(AbortSignal)));
    await waitFor(() => expect(screen.getAllByTestId('ticket-row')).toHaveLength(1));
    expect(within(screen.getByTestId('ticket-row')).getByText('Question about invoice')).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText('Status'), '');
    await waitFor(() => expect(ticketsApi.list).toHaveBeenLastCalledWith(undefined, expect.any(AbortSignal)));
    await waitFor(() => expect(screen.getAllByTestId('ticket-row')).toHaveLength(3));
  });

  it('reads the initial status filter from the URL and shows a filtered empty state', async () => {
    vi.mocked(ticketsApi.list).mockResolvedValue([]);

    renderRoute('/tickets', <TicketsPage />, '/tickets?status=resolved');

    expect(await screen.findByText('No resolved tickets.')).toBeInTheDocument();
    expect(screen.getByLabelText('Status')).toHaveValue('resolved');
    expect(ticketsApi.list).toHaveBeenCalledWith('resolved', expect.any(AbortSignal));
  });

  it('ignores an unknown status in the URL', async () => {
    vi.mocked(ticketsApi.list).mockResolvedValue(sampleTickets);

    renderRoute('/tickets', <TicketsPage />, '/tickets?status=closed');

    await screen.findAllByTestId('ticket-row');
    expect(ticketsApi.list).toHaveBeenCalledWith(undefined, expect.any(AbortSignal));
    expect(screen.getByLabelText('Status')).toHaveValue('');
  });

  it('shows API errors and allows retrying', async () => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.list)
      .mockRejectedValueOnce(new ApiError(500, 'The server had a problem.'))
      .mockResolvedValueOnce(sampleTickets);

    renderRoute('/tickets', <TicketsPage />);

    expect(await screen.findByRole('alert')).toHaveTextContent('The server had a problem.');
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findAllByTestId('ticket-row')).toHaveLength(3);
  });
});
