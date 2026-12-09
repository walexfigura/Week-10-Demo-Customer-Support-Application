import { useSearchParams } from 'react-router-dom';

import { ticketsApi } from '../api/tickets';
import { TICKET_STATUSES, type TicketStatus } from '../api/types';
import { useCurrentUser } from '../auth/useAuth';
import { Alert } from '../components/Alert';
import { Button, ButtonLink } from '../components/Button';
import { EmptyState } from '../components/EmptyState';
import { LoadingState } from '../components/LoadingState';
import { PageHeader } from '../components/PageHeader';
import { StatusFilter } from '../components/StatusFilter';
import { TicketTable } from '../components/TicketTable';
import { formatRole, formatStatus } from '../utils/format';
import { useAsync } from '../utils/useAsync';

function parseStatus(value: string | null): TicketStatus | null {
  return TICKET_STATUSES.find((status) => status === value) ?? null;
}

export function TicketsPage() {
  const user = useCurrentUser();
  const [searchParams, setSearchParams] = useSearchParams();
  const status = parseStatus(searchParams.get('status'));
  const tickets = useAsync((signal) => ticketsApi.list(status ?? undefined, signal), [status]);

  const handleStatusChange = (next: TicketStatus | null) => {
    setSearchParams(next ? { status: next } : {});
  };

  return (
    <>
      <PageHeader
        title="Support tickets"
        subtitle={
          <>
            {user.organization.name} · Signed in as {formatRole(user.role)}
          </>
        }
        actions={<ButtonLink to="/tickets/new">New ticket</ButtonLink>}
      />
      <section className="card card--flush" aria-label="Ticket list">
        <div className="toolbar">
          <StatusFilter value={status} onChange={handleStatusChange} />
          {tickets.data && !tickets.loading ? (
            <span className="toolbar__count" aria-live="polite">
              {tickets.data.length} {tickets.data.length === 1 ? 'ticket' : 'tickets'}
            </span>
          ) : null}
        </div>
        {tickets.loading ? <LoadingState label="Loading tickets…" /> : null}
        {!tickets.loading && tickets.error ? (
          <div className="card__body">
            <Alert>{tickets.error}</Alert>
            <Button variant="secondary" onClick={tickets.reload}>
              Try again
            </Button>
          </div>
        ) : null}
        {!tickets.loading && !tickets.error && tickets.data?.length === 0 ? (
          <EmptyState title={status ? `No ${formatStatus(status).toLowerCase()} tickets.` : 'No tickets yet.'}>
            {status ? 'Try a different status filter.' : 'Create a ticket to get started.'}
          </EmptyState>
        ) : null}
        {!tickets.loading && !tickets.error && tickets.data && tickets.data.length > 0 ? (
          <TicketTable tickets={tickets.data} />
        ) : null}
      </section>
    </>
  );
}
