import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError, type BlobResponse } from '../api/client';
import { ticketsApi } from '../api/tickets';
import type { CurrentUser } from '../api/types';
import { agentUser, managerUser, sampleTickets } from '../test/fixtures';
import { renderRoute } from '../test/render';
import { downloadBlob } from '../utils/download';
import { TicketsPage } from './TicketsPage';

const authMock = vi.hoisted(() => ({ user: null as CurrentUser | null }));

vi.mock('../auth/useAuth', () => ({
  useCurrentUser: () => authMock.user ?? managerUser,
}));

// jsdom has no URL.createObjectURL, so the browser download helper is replaced.
vi.mock('../utils/download', () => ({ downloadBlob: vi.fn() }));

describe('TicketsPage', () => {
  beforeEach(() => {
    authMock.user = null;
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

  describe('CSV export', () => {
    const csvResult = (): BlobResponse => ({
      blob: new Blob(['id,subject,status,created_at\r\n'], { type: 'text/csv' }),
      filename: 'tickets-all-20261209.csv',
    });

    beforeEach(() => {
      vi.mocked(ticketsApi.list).mockResolvedValue(sampleTickets);
      vi.spyOn(ticketsApi, 'exportCsv');
      vi.mocked(downloadBlob).mockReset();
    });

    it('shows a keyboard-activatable Export CSV button to managers and downloads the file', async () => {
      const user = userEvent.setup();
      const result = csvResult();
      vi.mocked(ticketsApi.exportCsv).mockResolvedValue(result);

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');

      const button = screen.getByRole('button', { name: 'Export CSV' });
      expect(button.tagName).toBe('BUTTON');
      expect(button).toHaveAttribute('type', 'button');
      button.focus();
      expect(button).toHaveFocus();
      await user.keyboard('{Enter}');

      await waitFor(() => expect(downloadBlob).toHaveBeenCalledWith(result.blob, 'tickets-all-20261209.csv'));
      expect(ticketsApi.exportCsv).toHaveBeenCalledTimes(1);
      expect(ticketsApi.exportCsv).toHaveBeenCalledWith(undefined);
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();

      await waitFor(() => expect(screen.getByRole('button', { name: 'Export CSV' })).toBeEnabled());
      screen.getByRole('button', { name: 'Export CSV' }).focus();
      await user.keyboard(' ');
      await waitFor(() => expect(ticketsApi.exportCsv).toHaveBeenCalledTimes(2));
    });

    it('exports with the status currently in the URL', async () => {
      const user = userEvent.setup();
      vi.mocked(ticketsApi.exportCsv).mockResolvedValue(csvResult());

      renderRoute('/tickets', <TicketsPage />, '/tickets?status=pending');
      await screen.findAllByTestId('ticket-row');

      await user.click(screen.getByRole('button', { name: 'Export CSV' }));

      await waitFor(() => expect(ticketsApi.exportCsv).toHaveBeenCalledWith('pending'));
    });

    it('falls back to tickets.csv when no filename is provided', async () => {
      const user = userEvent.setup();
      const result: BlobResponse = { blob: new Blob(['x']), filename: null };
      vi.mocked(ticketsApi.exportCsv).mockResolvedValue(result);

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');
      await user.click(screen.getByRole('button', { name: 'Export CSV' }));

      await waitFor(() => expect(downloadBlob).toHaveBeenCalledWith(result.blob, 'tickets.csv'));
    });

    it('shows a busy, disabled state while the export is pending and ignores repeat clicks', async () => {
      const user = userEvent.setup();
      let resolveExport: (value: BlobResponse) => void = () => undefined;
      vi.mocked(ticketsApi.exportCsv).mockImplementation(
        () =>
          new Promise<BlobResponse>((resolve) => {
            resolveExport = resolve;
          }),
      );

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');
      await user.click(screen.getByRole('button', { name: 'Export CSV' }));

      const busy = await screen.findByRole('button', { name: 'Exporting…' });
      expect(busy).toBeDisabled();
      expect(busy).toHaveAttribute('aria-busy', 'true');
      await user.click(busy);
      expect(ticketsApi.exportCsv).toHaveBeenCalledTimes(1);

      resolveExport(csvResult());

      const idle = await screen.findByRole('button', { name: 'Export CSV' });
      expect(idle).toBeEnabled();
      expect(idle).not.toHaveAttribute('aria-busy', 'true');
      expect(downloadBlob).toHaveBeenCalledTimes(1);
    });

    it('shows a permission alert on 403 and clears it on retry', async () => {
      const user = userEvent.setup();
      vi.mocked(ticketsApi.exportCsv)
        .mockRejectedValueOnce(new ApiError(403, 'Forbidden'))
        .mockResolvedValueOnce(csvResult());

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();

      await user.click(screen.getByRole('button', { name: 'Export CSV' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('You do not have permission to export tickets.');
      expect(downloadBlob).not.toHaveBeenCalled();

      await user.click(screen.getByRole('button', { name: 'Export CSV' }));
      await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument());
      expect(downloadBlob).toHaveBeenCalledTimes(1);
    });

    it('shows the network error message in an alert', async () => {
      const user = userEvent.setup();
      vi.mocked(ticketsApi.exportCsv).mockRejectedValue(
        new ApiError(0, 'Unable to reach the server. Check your connection and try again.'),
      );

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');
      await user.click(screen.getByRole('button', { name: 'Export CSV' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Unable to reach the server');
      expect(screen.getByRole('button', { name: 'Export CSV' })).toBeEnabled();
    });

    it('shows a generic message for unexpected errors', async () => {
      const user = userEvent.setup();
      vi.mocked(ticketsApi.exportCsv).mockRejectedValue(new Error('boom'));

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');
      await user.click(screen.getByRole('button', { name: 'Export CSV' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Export failed. Please try again.');
    });

    it('does not show the export button to support agents', async () => {
      authMock.user = agentUser;

      renderRoute('/tickets', <TicketsPage />);
      await screen.findAllByTestId('ticket-row');

      expect(screen.getByText(/Signed in as Support Agent/)).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /export/i })).not.toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'New ticket' })).toBeInTheDocument();
      expect(ticketsApi.exportCsv).not.toHaveBeenCalled();
    });
  });
});
