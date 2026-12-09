import { Link } from 'react-router-dom';

import type { TicketSummary } from '../api/types';
import { formatDate, formatStatus, formatTicketId } from '../utils/format';

export function TicketTable({ tickets }: { tickets: TicketSummary[] }) {
  return (
    <div className="table-wrapper">
      <table className="table">
        <thead>
          <tr>
            <th scope="col">Ticket ID</th>
            <th scope="col">Subject</th>
            <th scope="col">Status</th>
            <th scope="col">Assigned to</th>
            <th scope="col">Created</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.id} data-testid="ticket-row">
              <td className="table__id">{formatTicketId(ticket.id)}</td>
              <td>
                <Link to={`/tickets/${ticket.id}`} className="table__link">
                  {ticket.subject}
                </Link>
                <div className="table__secondary">{ticket.customer_name}</div>
              </td>
              <td data-testid="ticket-status">{formatStatus(ticket.status)}</td>
              <td>{ticket.assigned_user?.display_name ?? <span className="muted">Unassigned</span>}</td>
              <td>
                <time dateTime={ticket.created_at}>{formatDate(ticket.created_at)}</time>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
