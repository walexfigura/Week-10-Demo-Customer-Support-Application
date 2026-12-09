import { useId } from 'react';

import { TICKET_STATUSES, type TicketStatus } from '../api/types';
import { formatStatus } from '../utils/format';

interface StatusFilterProps {
  value: TicketStatus | null;
  onChange: (status: TicketStatus | null) => void;
}

export function StatusFilter({ value, onChange }: StatusFilterProps) {
  const id = useId();
  return (
    <div className="status-filter">
      <label htmlFor={id}>Status</label>
      <select
        id={id}
        className="select"
        value={value ?? ''}
        onChange={(event) => onChange((event.target.value || null) as TicketStatus | null)}
      >
        <option value="">All statuses</option>
        {TICKET_STATUSES.map((status) => (
          <option key={status} value={status}>
            {formatStatus(status)}
          </option>
        ))}
      </select>
    </div>
  );
}
