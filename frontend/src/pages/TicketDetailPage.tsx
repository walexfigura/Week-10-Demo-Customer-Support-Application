import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import { ApiError } from '../api/client';
import { ticketsApi } from '../api/tickets';
import type { TicketStatus } from '../api/types';
import { Alert } from '../components/Alert';
import { Button, ButtonLink } from '../components/Button';
import { EmptyState } from '../components/EmptyState';
import { LoadingState } from '../components/LoadingState';
import { NotesPanel } from '../components/NotesPanel';
import { PageHeader } from '../components/PageHeader';
import { StatusSelect } from '../components/StatusSelect';
import { formatDateTime, formatStatus, formatTicketId } from '../utils/format';
import { useAsync } from '../utils/useAsync';

export function TicketDetailPage() {
  const ticketId = Number(useParams().ticketId);
  const ticket = useAsync((signal) => ticketsApi.get(ticketId, signal), [ticketId]);
  const [pendingStatus, setPendingStatus] = useState<TicketStatus | null>(null);
  const [statusMessage, setStatusMessage] = useState<{ tone: 'error' | 'success'; text: string } | null>(null);
  const [savingStatus, setSavingStatus] = useState(false);

  if (!Number.isInteger(ticketId) || ticketId < 1) {
    return <EmptyState title="Ticket not found." />;
  }
  if (ticket.loading) return <LoadingState label="Loading ticket…" />;
  if (ticket.error || !ticket.data) {
    return (
      <div className="stack">
        <Alert>{ticket.error ?? 'Ticket not found.'}</Alert>
        <Link to="/tickets">Back to tickets</Link>
      </div>
    );
  }

  const current = ticket.data;
  const selectedStatus = pendingStatus ?? current.status;

  const handleStatusUpdate = async () => {
    if (selectedStatus === current.status) return;
    setSavingStatus(true);
    setStatusMessage(null);
    try {
      const updated = await ticketsApi.update(current.id, { status: selectedStatus });
      ticket.setData(updated);
      setPendingStatus(null);
      setStatusMessage({ tone: 'success', text: `Status updated to ${formatStatus(updated.status)}.` });
    } catch (err) {
      setStatusMessage({
        tone: 'error',
        text: err instanceof ApiError ? err.message : 'Unable to update status.',
      });
    } finally {
      setSavingStatus(false);
    }
  };

  return (
    <>
      <PageHeader
        breadcrumb={<Link to="/tickets">← Back to tickets</Link>}
        title={current.subject}
        subtitle={`Ticket ${formatTicketId(current.id)}`}
        actions={
          <ButtonLink variant="secondary" to={`/tickets/${current.id}/edit`}>
            Edit ticket
          </ButtonLink>
        }
      />
      <div className="detail-layout">
        <div className="stack">
          <section className="card" aria-labelledby="description-heading">
            <h2 id="description-heading" className="card__title">
              Description
            </h2>
            <p className="ticket-description">{current.description}</p>
          </section>
          <NotesPanel ticketId={current.id} />
        </div>
        <aside className="stack">
          <section className="card" aria-labelledby="details-heading">
            <h2 id="details-heading" className="card__title">
              Details
            </h2>
            <dl className="details">
              <dt>Status</dt>
              <dd data-testid="ticket-detail-status">{formatStatus(current.status)}</dd>
              <dt>Customer</dt>
              <dd>
                {current.customer_name}
                <div className="muted">{current.customer_email}</div>
              </dd>
              <dt>Assigned to</dt>
              <dd>{current.assigned_user?.display_name ?? <span className="muted">Unassigned</span>}</dd>
              <dt>Created</dt>
              <dd>
                <time dateTime={current.created_at}>{formatDateTime(current.created_at)}</time>
              </dd>
              <dt>Last updated</dt>
              <dd>
                <time dateTime={current.updated_at}>{formatDateTime(current.updated_at)}</time>
              </dd>
            </dl>
          </section>
          <section className="card" aria-labelledby="status-heading">
            <h2 id="status-heading" className="card__title">
              Change status
            </h2>
            <div className="status-editor">
              <label htmlFor="ticket-status-select" className="visually-hidden">
                New status
              </label>
              <StatusSelect
                id="ticket-status-select"
                value={selectedStatus}
                onChange={(status) => {
                  setPendingStatus(status);
                  setStatusMessage(null);
                }}
                disabled={savingStatus}
              />
              <Button onClick={handleStatusUpdate} disabled={savingStatus || selectedStatus === current.status}>
                {savingStatus ? 'Updating…' : 'Update status'}
              </Button>
            </div>
            {statusMessage ? <Alert tone={statusMessage.tone}>{statusMessage.text}</Alert> : null}
          </section>
        </aside>
      </div>
    </>
  );
}
