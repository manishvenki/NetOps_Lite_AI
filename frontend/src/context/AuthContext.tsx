import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, REFRESH_STORAGE_KEY, TOKEN_STORAGE_KEY } from '../api/client';
import type { AuthResponse, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isStaff: boolean;
  isAdmin: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string, department: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>('/auth/me');
      setUser(res.data);
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(REFRESH_STORAGE_KEY);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
    const onExpired = () => setUser(null);
    window.addEventListener('netops:session-expired', onExpired);
    return () => window.removeEventListener('netops:session-expired', onExpired);
  }, [refreshProfile]);

  const applySession = (data: AuthResponse) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    localStorage.setItem(REFRESH_STORAGE_KEY, data.refresh_token);
    setUser(data.user);
  };

  const login = async (email: string, password: string) => {
    const res = await api.post<AuthResponse>('/auth/login', { email, password });
    applySession(res.data);
  };

  const register = async (
    fullName: string,
    email: string,
    password: string,
    department: string
  ) => {
    const res = await api.post<AuthResponse>('/auth/register', {
      full_name: fullName,
      email,
      password,
      department,
    });
    applySession(res.data);
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem(REFRESH_STORAGE_KEY);
    try {
      await api.post('/auth/logout', refreshToken ? { refresh_token: refreshToken } : {});
    } catch {
      // Ignore logout network error
    } finally {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(REFRESH_STORAGE_KEY);
      setUser(null);
    }
  };

  const isAdmin = user?.role === 'Administrator';
  const isStaff = user?.role === 'Administrator' || user?.role === 'IT Support Engineer';

  return (
    <AuthContext.Provider
      value={{ user, loading, isStaff, isAdmin, login, register, logout, refreshProfile }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
