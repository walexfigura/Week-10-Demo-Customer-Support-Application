import type { SelectHTMLAttributes } from 'react';

import { TICKET_STATUSES, type TicketStatus } from '../api/types';
import { formatStatus } from '../utils/format';

interface StatusSelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'value' | 'onChange'> {
  value: TicketStatus;
  onChange: (status: TicketStatus) => void;
}

export function StatusSelect({ value, onChange, className = '', ...props }: StatusSelectProps) {
  return (
    <select
      className={`select ${className}`.trim()}
      value={value}
      onChange={(event) => onChange(event.target.value as TicketStatus)}
      {...props}
    >
      {TICKET_STATUSES.map((status) => (
        <option key={status} value={status}>
          {formatStatus(status)}
        </option>
      ))}
    </select>
  );
}
