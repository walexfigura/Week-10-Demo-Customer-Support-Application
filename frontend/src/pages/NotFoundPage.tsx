import { Link } from 'react-router-dom';

import { EmptyState } from '../components/EmptyState';

export function NotFoundPage() {
  return (
    <EmptyState title="Page not found.">
      <Link to="/tickets">Go to tickets</Link>
    </EmptyState>
  );
}
