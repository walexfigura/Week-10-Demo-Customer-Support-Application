import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { sampleTickets } from '../test/fixtures';
import { TicketTable } from './TicketTable';

describe('TicketTable', () => {
  it('renders the expected columns and one row per ticket', () => {
    render(
      <MemoryRouter>
        <TicketTable tickets={sampleTickets} />
      </MemoryRouter>,
    );

    const headers = screen.getAllByRole('columnheader').map((header) => header.textContent);
    expect(headers).toEqual(['Ticket ID', 'Subject', 'Status', 'Assigned to', 'Created']);

    const rows = screen.getAllByTestId('ticket-row');
    expect(rows).toHaveLength(3);

    const firstRow = within(rows[0]!);
    expect(firstRow.getByText('#1')).toBeInTheDocument();
    expect(firstRow.getByRole('link', { name: 'Unable to update account' })).toHaveAttribute('href', '/tickets/1');
    expect(firstRow.getByText('Open')).toBeInTheDocument();
    expect(firstRow.getByText('Alex Rivera')).toBeInTheDocument();
    expect(firstRow.getByText('Sep 1, 2026')).toBeInTheDocument();

    expect(within(rows[1]!).getByText('Unassigned')).toBeInTheDocument();
    expect(within(rows[1]!).getByText('Pending')).toBeInTheDocument();
    expect(within(rows[2]!).getByText('Resolved')).toBeInTheDocument();
  });
});
