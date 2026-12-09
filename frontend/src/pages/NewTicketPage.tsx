import { Link, useNavigate } from 'react-router-dom';

import { ticketsApi, usersApi } from '../api/tickets';
import { Alert } from '../components/Alert';
import { LoadingState } from '../components/LoadingState';
import { PageHeader } from '../components/PageHeader';
import { TicketForm } from '../components/TicketForm';
import { useAsync } from '../utils/useAsync';

export function NewTicketPage() {
  const navigate = useNavigate();
  const users = useAsync((signal) => usersApi.listOrganizationUsers(signal), []);

  return (
    <>
      <PageHeader breadcrumb={<Link to="/tickets">← Back to tickets</Link>} title="New ticket" />
      {users.loading ? <LoadingState /> : null}
      {users.error ? <Alert>{users.error}</Alert> : null}
      {users.data ? (
        <TicketForm
          users={users.data}
          submitLabel="Create ticket"
          onCancel={() => navigate('/tickets')}
          onSubmit={async (values) => {
            const created = await ticketsApi.create(values);
            navigate(`/tickets/${created.id}`);
          }}
        />
      ) : null}
    </>
  );
}
