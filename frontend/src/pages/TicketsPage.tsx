import { useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import { ApiError } from '../api/client';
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
import { downloadBlob } from '../utils/download';
import { formatRole, formatStatus } from '../utils/format';
import { canExportTickets } from '../utils/permissions';
import { useAsync } from '../utils/useAsync';

function parseStatus(value: string | null): TicketStatus | null {
  return TICKET_STATUSES.find((status) => status === value) ?? null;
}

const EXPORT_FAILED_MESSAGE = 'Export failed. Please try again.';

function exportErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return 'You do not have permission to export tickets.';
    return error.message || EXPORT_FAILED_MESSAGE;
  }
  return EXPORT_FAILED_MESSAGE;
}

export function TicketsPage() {
  const user = useCurrentUser();
  const [searchParams, setSearchParams] = useSearchParams();
  const status = parseStatus(searchParams.get('status'));
  const tickets = useAsync((signal) => ticketsApi.list(status ?? undefined, signal), [status]);

  const showExport = canExportTickets(user);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const exportingRef = useRef(false);

  const handleStatusChange = (next: TicketStatus | null) => {
    setSearchParams(next ? { status: next } : {});
  };

  const handleExport = async () => {
    if (exportingRef.current) return;
    exportingRef.current = true;
    setExporting(true);
    setExportError(null);
    try {
      const result = await ticketsApi.exportCsv(status ?? undefined);
      downloadBlob(result.blob, result.filename ?? 'tickets.csv');
    } catch (error) {
      setExportError(exportErrorMessage(error));
    } finally {
      exportingRef.current = false;
      setExporting(false);
    }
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
        actions={
          <>
            {showExport ? (
              <Button
                variant="secondary"
                onClick={() => void handleExport()}
                disabled={exporting}
                aria-busy={exporting}
              >
                {exporting ? 'Exporting…' : 'Export CSV'}
              </Button>
            ) : null}
            <ButtonLink to="/tickets/new">New ticket</ButtonLink>
          </>
        }
      />
      {exportError ? (
        <div className="page-alert">
          <Alert>{exportError}</Alert>
        </div>
      ) : null}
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
