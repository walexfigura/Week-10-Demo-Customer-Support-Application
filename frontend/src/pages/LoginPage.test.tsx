import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

import { ApiError } from '../api/client';
import { LoginPage } from './LoginPage';

const signIn = vi.fn();
vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({ status: 'anonymous', user: null, signIn, signOut: vi.fn() }),
}));

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={['/login']}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/tickets" element={<div>Tickets page</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('LoginPage', () => {
  it('lists the local demonstration accounts', () => {
    renderLogin();
    expect(screen.getByRole('heading', { name: 'Local demonstration accounts' })).toBeInTheDocument();
    expect(screen.getByText('maya.manager@alder.example')).toBeInTheDocument();
    expect(screen.getByText('avery.agent@birch.example')).toBeInTheDocument();
  });

  it('requires email and password', async () => {
    const user = userEvent.setup();
    renderLogin();
    await user.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Enter your email and password.');
    expect(signIn).not.toHaveBeenCalled();
  });

  it('shows the API error for invalid credentials', async () => {
    const user = userEvent.setup();
    signIn.mockRejectedValueOnce(new ApiError(401, 'Invalid email or password.'));
    renderLogin();

    await user.type(screen.getByLabelText('Email'), 'maya.manager@alder.example');
    await user.type(screen.getByLabelText('Password'), 'wrong');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.');
  });

  it('navigates to the tickets page after signing in', async () => {
    const user = userEvent.setup();
    signIn.mockResolvedValueOnce(undefined);
    renderLogin();

    await user.type(screen.getByLabelText('Email'), 'maya.manager@alder.example');
    await user.type(screen.getByLabelText('Password'), 'SupportDemo!2026');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(signIn).toHaveBeenCalledWith('maya.manager@alder.example', 'SupportDemo!2026');
    expect(await screen.findByText('Tickets page')).toBeInTheDocument();
  });
});
