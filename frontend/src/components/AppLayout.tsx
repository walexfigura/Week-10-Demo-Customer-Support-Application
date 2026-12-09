import { NavLink, Outlet, useNavigate } from 'react-router-dom';

import { useAuth, useCurrentUser } from '../auth/useAuth';
import { formatRole } from '../utils/format';
import { Button } from './Button';

export function AppLayout() {
  const user = useCurrentUser();
  const { signOut } = useAuth();
  const navigate = useNavigate();

  const handleSignOut = async () => {
    await signOut();
    navigate('/login', { replace: true });
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__inner">
          <div className="app-header__brand">
            <span className="brand-mark" aria-hidden="true" />
            <span className="brand-name">Support Console</span>
          </div>
          <nav aria-label="Main navigation" className="app-nav">
            <NavLink to="/tickets" end>
              Tickets
            </NavLink>
            <NavLink to="/tickets/new">New ticket</NavLink>
          </nav>
          <div className="app-header__account">
            <div className="account-summary" data-testid="account-summary">
              <span className="account-summary__org">{user.organization.name}</span>
              <span className="account-summary__user">
                {user.display_name} · {formatRole(user.role)}
              </span>
            </div>
            <Button variant="secondary" onClick={handleSignOut}>
              Sign out
            </Button>
          </div>
        </div>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
