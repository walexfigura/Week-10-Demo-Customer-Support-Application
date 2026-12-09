import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';

import { authApi } from '../api/auth';
import { onUnauthorized, sessionToken } from '../api/client';
import type { CurrentUser } from '../api/types';
import { AuthContext, type AuthStatus } from './useAuth';

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [status, setStatus] = useState<AuthStatus>(() => (sessionToken.get() ? 'loading' : 'anonymous'));

  useEffect(() => {
    onUnauthorized(() => {
      setUser(null);
      setStatus('anonymous');
    });
    return () => onUnauthorized(null);
  }, []);

  useEffect(() => {
    if (!sessionToken.get()) return;
    authApi
      .me()
      .then((currentUser) => {
        setUser(currentUser);
        setStatus('authenticated');
      })
      .catch(() => {
        sessionToken.clear();
        setUser(null);
        setStatus('anonymous');
      });
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    const response = await authApi.login(email, password);
    sessionToken.set(response.access_token);
    setUser(response.user);
    setStatus('authenticated');
  }, []);

  const signOut = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // The local session is cleared even if the server session already expired.
    } finally {
      sessionToken.clear();
      setUser(null);
      setStatus('anonymous');
    }
  }, []);

  const value = useMemo(() => ({ status, user, signIn, signOut }), [status, user, signIn, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
