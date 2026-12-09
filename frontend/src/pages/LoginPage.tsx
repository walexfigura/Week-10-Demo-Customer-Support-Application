import { useState, type FormEvent } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';

import { ApiError } from '../api/client';
import { useAuth } from '../auth/useAuth';
import { Alert } from '../components/Alert';
import { Button } from '../components/Button';
import { FormField } from '../components/FormField';

const DEMO_ACCOUNTS = [
  { organization: 'Alder Labs (Org A)', role: 'Support Manager', email: 'maya.manager@alder.example' },
  { organization: 'Alder Labs (Org A)', role: 'Support Agent', email: 'alex.agent@alder.example' },
  { organization: 'Birch Outfitters (Org B)', role: 'Support Manager', email: 'morgan.manager@birch.example' },
  { organization: 'Birch Outfitters (Org B)', role: 'Support Agent', email: 'avery.agent@birch.example' },
];
const DEMO_PASSWORD = 'SupportDemo!2026';

export function LoginPage() {
  const { status, signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const redirectTo = (location.state as { from?: string } | null)?.from ?? '/tickets';
  if (status === 'authenticated') return <Navigate to={redirectTo} replace />;

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!email.trim() || !password) {
      setError('Enter your email and password.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await signIn(email.trim(), password);
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to sign in. Please try again.');
      setSubmitting(false);
    }
  };

  return (
    <div className="login">
      <div className="login__panel">
        <div className="login__brand">
          <span className="brand-mark" aria-hidden="true" />
          <span className="brand-name">Support Console</span>
        </div>
        <h1 className="login__title">Sign in</h1>
        <p className="login__subtitle">Manage your organization's customer support tickets.</p>
        <form className="form" onSubmit={handleSubmit} noValidate>
          {error ? <Alert>{error}</Alert> : null}
          <FormField label="Email">
            <input
              className="input"
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </FormField>
          <FormField label="Password">
            <input
              className="input"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </FormField>
          <Button type="submit" className="button--block" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign in'}
          </Button>
        </form>
      </div>
      <aside className="login__demo" aria-labelledby="demo-accounts-heading">
        <h2 id="demo-accounts-heading">Local demonstration accounts</h2>
        <p>
          All accounts use the password <code>{DEMO_PASSWORD}</code>. These fictional accounts exist only in
          locally seeded data.
        </p>
        <table className="table table--compact">
          <thead>
            <tr>
              <th scope="col">Organization</th>
              <th scope="col">Role</th>
              <th scope="col">Email</th>
            </tr>
          </thead>
          <tbody>
            {DEMO_ACCOUNTS.map((account) => (
              <tr key={account.email}>
                <td>{account.organization}</td>
                <td>{account.role}</td>
                <td>
                  <code>{account.email}</code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </aside>
    </div>
  );
}
