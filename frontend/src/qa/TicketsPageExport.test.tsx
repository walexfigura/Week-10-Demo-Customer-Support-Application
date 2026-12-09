// TC-14 – TC-18 (AC-11, AC-12): Export CSV control on the ticket dashboard.
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError, type BlobResponse } from '../api/client';
import { ticketsApi } from '../api/tickets';
import type { CurrentUser } from '../api/types';
import { TicketsPage } from '../pages/TicketsPage';
import { managerUser, sampleTickets } from '../test/fixtures';
import { renderRoute } from '../test/render';
import { downloadBlob } from '../utils/download';

const auth = vi.hoisted(() => ({ user: null as unknown }));

vi.mock('../auth/useAuth', () => ({ useCurrentUser: () => auth.user }));
vi.mock('../utils/download', () => ({ downloadBlob: vi.fn() }));

const agentUser: CurrentUser = {
  id: 2,
  display_name: 'Alex Rivera',
  email: 'alex.agent@alder.example',
  role: 'support_agent',
  organization: { id: 1, name: 'Alder Labs' },
};

function csvResult(filename: string | null): BlobResponse {
  return { blob: new Blob(['id,subject,status,created_at\r\n'], { type: 'text/csv' }), filename };
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

async function findExportButton() {
  await screen.findAllByTestId('ticket-row');
  return screen.getByRole('button', { name: /export csv/i });
}

describe('TicketsPage export control', () => {
  beforeEach(() => {
    auth.user = managerUser;
    vi.mocked(downloadBlob).mockReset();
    vi.spyOn(ticketsApi, 'list').mockResolvedValue(sampleTickets);
    vi.spyOn(ticketsApi, 'exportCsv');
  });

  it('TC-14: is a keyboard-operable button that exports the selected status', async () => {
    const user = userEvent.setup();
    const result = csvResult('tickets-pending-20261209.csv');
    vi.mocked(ticketsApi.exportCsv).mockResolvedValue(result);

    renderRoute('/tickets', <TicketsPage />, '/tickets?status=pending');
    const button = await findExportButton();

    expect(button.tagName).toBe('BUTTON');
    expect(button).toHaveAttribute('type', 'button');
    expect(button).toBeEnabled();

    let reached = false;
    for (let i = 0; i < 20 && !reached; i += 1) {
      await user.tab();
      reached = document.activeElement === button;
    }
    expect(reached).toBe(true);
    expect(button).toHaveFocus();
    await user.keyboard('{Enter}');

    await waitFor(() => expect(downloadBlob).toHaveBeenCalledOnce());
    expect(ticketsApi.exportCsv).toHaveBeenCalledOnce();
    expect(ticketsApi.exportCsv).toHaveBeenCalledWith('pending');
    expect(downloadBlob).toHaveBeenCalledWith(result.blob, 'tickets-pending-20261209.csv');
  });

  it('TC-15: exports all tickets with no status and falls back to tickets.csv', async () => {
    const user = userEvent.setup();
    const result = csvResult(null);
    vi.mocked(ticketsApi.exportCsv).mockResolvedValue(result);

    renderRoute('/tickets', <TicketsPage />);
    await user.click(await findExportButton());

    await waitFor(() => expect(downloadBlob).toHaveBeenCalledOnce());
    expect(ticketsApi.exportCsv).toHaveBeenCalledOnce();
    expect(vi.mocked(ticketsApi.exportCsv).mock.calls[0]![0]).toBeUndefined();
    expect(downloadBlob).toHaveBeenCalledWith(result.blob, 'tickets.csv');
  });

  it('TC-15: follows the filter changed in the UI', async () => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.exportCsv).mockResolvedValue(csvResult('tickets-open-20261209.csv'));

    renderRoute('/tickets', <TicketsPage />);
    await findExportButton();
    await user.selectOptions(screen.getByLabelText('Status'), 'open');
    await waitFor(() => expect(ticketsApi.list).toHaveBeenCalledWith('open', expect.any(AbortSignal)));
    await user.click(await findExportButton());

    await waitFor(() => expect(ticketsApi.exportCsv).toHaveBeenCalledOnce());
    expect(ticketsApi.exportCsv).toHaveBeenCalledWith('open');
    await waitFor(() => expect(downloadBlob).toHaveBeenCalledWith(expect.any(Blob), 'tickets-open-20261209.csv'));
  });

  it('TC-16: is not shown to support agents', async () => {
    auth.user = agentUser;

    renderRoute('/tickets', <TicketsPage />);
    await screen.findAllByTestId('ticket-row');

    expect(screen.queryByRole('button', { name: /export/i })).toBeNull();
    expect(ticketsApi.exportCsv).not.toHaveBeenCalled();
  });

  it('TC-17: shows a busy, disabled state while the export runs', async () => {
    const user = userEvent.setup();
    const pending = deferred<BlobResponse>();
    vi.mocked(ticketsApi.exportCsv).mockReturnValue(pending.promise);

    renderRoute('/tickets', <TicketsPage />);
    const button = await findExportButton();
    await user.click(button);

    const busy = await screen.findByRole('button', { name: /export/i });
    await waitFor(() => expect(busy).toBeDisabled());
    expect(busy).toHaveAttribute('aria-busy', 'true');
    await user.click(busy);
    expect(ticketsApi.exportCsv).toHaveBeenCalledOnce();

    pending.resolve(csvResult('tickets-all-20261209.csv'));

    await waitFor(() => expect(screen.getByRole('button', { name: /export csv/i })).toBeEnabled());
    expect(screen.getByRole('button', { name: /export csv/i })).not.toHaveAttribute('aria-busy', 'true');
    expect(downloadBlob).toHaveBeenCalledOnce();
  });

  it.each([
    ['403', new ApiError(403, 'You do not have permission to perform this action.'), /permission/i],
    [
      'network',
      new ApiError(0, 'Unable to reach the server. Check your connection and try again.'),
      /unable to reach the server|export failed/i,
    ],
    ['generic', new Error('Something broke'), /something broke|export failed\. please try again\./i],
  ])('TC-18: shows an accessible error for a %s failure and recovers on retry', async (_label, error, message) => {
    const user = userEvent.setup();
    vi.mocked(ticketsApi.exportCsv)
      .mockRejectedValueOnce(error)
      .mockResolvedValueOnce(csvResult('tickets-all-20261209.csv'));

    renderRoute('/tickets', <TicketsPage />);
    await user.click(await findExportButton());

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(message);
    expect(alert.textContent?.trim()).not.toBe('');
    expect(downloadBlob).not.toHaveBeenCalled();
    const button = screen.getByRole('button', { name: /export csv/i });
    await waitFor(() => expect(button).toBeEnabled());

    await user.click(button);

    await waitFor(() => expect(downloadBlob).toHaveBeenCalledOnce());
    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument());
    expect(ticketsApi.exportCsv).toHaveBeenCalledTimes(2);
  });
});
