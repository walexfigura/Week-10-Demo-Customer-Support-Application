import { Link, useNavigate, useParams } from 'react-router-dom';

import { ticketsApi, usersApi } from '../api/tickets';
import { Alert } from '../components/Alert';
import { LoadingState } from '../components/LoadingState';
import { PageHeader } from '../components/PageHeader';
import { TicketForm } from '../components/TicketForm';
import { formatTicketId } from '../utils/format';
import { useAsync } from '../utils/useAsync';

export function EditTicketPage() {
  const ticketId = Number(useParams().ticketId);
  const navigate = useNavigate();
  const data = useAsync(
    async (signal) => {
      const [ticket, users] = await Promise.all([
        ticketsApi.get(ticketId, signal),
        usersApi.listOrganizationUsers(signal),
      ]);
      return { ticket, users };
    },
    [ticketId],
  );

  if (data.loading) return <LoadingState label="Loading ticket…" />;
  if (data.error || !data.data) return <Alert>{data.error ?? 'Ticket not found.'}</Alert>;

  const { ticket, users } = data.data;
  return (
    <>
      <PageHeader
        breadcrumb={<Link to={`/tickets/${ticket.id}`}>← Back to ticket</Link>}
        title={`Edit ticket ${formatTicketId(ticket.id)}`}
      />
      <TicketForm
        users={users}
        submitLabel="Save changes"
        initialValues={{
          subject: ticket.subject,
          description: ticket.description,
          customer_name: ticket.customer_name,
          customer_email: ticket.customer_email,
          status: ticket.status,
          assigned_user_id: ticket.assigned_user?.id ?? null,
        }}
        onCancel={() => navigate(`/tickets/${ticket.id}`)}
        onSubmit={async (values) => {
          await ticketsApi.update(ticket.id, values);
          navigate(`/tickets/${ticket.id}`);
        }}
      />
    </>
  );
}
