import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authApi, getRefreshToken, setAuthTokens } from '@/services/api';
import type { User } from '@/types/api';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isAnalyst: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (full_name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const hydrate = useCallback(async () => {
    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      setLoading(false);
      return;
    }
    try {
      const data = await authApi.refresh(refreshToken);
      setAuthTokens(data.access_token, data.refresh_token);
      setUser(data.user);
    } catch {
      setAuthTokens(null, null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void hydrate();
  }, [hydrate]);

  const login = async (email: string, password: string) => {
    const res = await authApi.login({ email, password });
    setAuthTokens(res.access_token, res.refresh_token);
    setUser(res.user);
  };

  const register = async (full_name: string, email: string, password: string) => {
    const res = await authApi.register({ full_name, email, password });
    setAuthTokens(res.access_token, res.refresh_token);
    setUser(res.user);
  };

  const logout = async () => {
    try {
      await authApi.logout(getRefreshToken());
    } finally {
      setAuthTokens(null, null);
      setUser(null);
    }
  };

  const refreshProfile = async () => {
    const me = await authApi.me();
    setUser(me);
  };

  const roles = user?.roles ?? [];
  const isAdmin = roles.includes('admin');
  const isAnalyst = isAdmin || roles.includes('analyst');

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: !!user,
        isAdmin,
        isAnalyst,
        login,
        register,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
