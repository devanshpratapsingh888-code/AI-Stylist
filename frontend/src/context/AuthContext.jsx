import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { AUTH_TOKEN_KEY, AUTH_USER_KEY } from '../constants';
import { fetchCurrentUser, loginUser, logoutUser, registerUser } from '../api/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(AUTH_TOKEN_KEY));
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem(AUTH_USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(localStorage.getItem(AUTH_TOKEN_KEY)));
  const [sessionExpired, setSessionExpired] = useState(false);

  const clearSession = useCallback((expired = false) => {
    localStorage.removeItem(AUTH_TOKEN_KEY);
    localStorage.removeItem(AUTH_USER_KEY);
    setToken(null);
    setUser(null);
    setSessionExpired(expired);
  }, []);

  const persistSession = useCallback((data) => {
    localStorage.setItem(AUTH_TOKEN_KEY, data.access_token);
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    setSessionExpired(false);
    return data.user;
  }, []);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    let active = true;
    fetchCurrentUser(token)
      .then((me) => {
        if (!active) return;
        localStorage.setItem(AUTH_USER_KEY, JSON.stringify(me));
        setUser(me);
        setSessionExpired(false);
      })
      .catch(() => {
        if (active) clearSession(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, clearSession]);

  useEffect(() => {
    const onUnauthorized = () => clearSession(true);
    window.addEventListener('fitsense:unauthorized', onUnauthorized);
    return () => window.removeEventListener('fitsense:unauthorized', onUnauthorized);
  }, [clearSession]);

  const login = useCallback(
    async (email, password) => {
      const data = await loginUser(email, password);
      return persistSession(data);
    },
    [persistSession],
  );

  const register = useCallback(
    async (email, password) => {
      const data = await registerUser(email, password);
      return persistSession(data);
    },
    [persistSession],
  );

  const logout = useCallback(async () => {
    const currentToken = localStorage.getItem(AUTH_TOKEN_KEY);
    clearSession(false);
    await logoutUser(currentToken);
  }, [clearSession]);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        sessionExpired,
        isAuthenticated: Boolean(token && user),
        isAdmin: user?.role === 'admin',
        login,
        register,
        logout,
        clearSessionExpired: () => setSessionExpired(false),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
