import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest, REFRESH_STORAGE_KEY, TOKEN_STORAGE_KEY } from '@/api/client';
import type { TokenResponse, User } from '@/types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  activeProjectId: string | null;
  setActiveProjectId: (id: string | null) => void;
  login: (email: string, password: string) => Promise<User>;
  register: (fullName: string, email: string, password: string, role: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);
const ACTIVE_PROJECT_KEY = 'capstonex_active_project_id';

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [activeProjectId, setActiveProjectIdState] = useState<string | null>(
    () => localStorage.getItem(ACTIVE_PROJECT_KEY),
  );

  const setActiveProjectId = useCallback((id: string | null) => {
    setActiveProjectIdState(id);
    if (id) {
      localStorage.setItem(ACTIVE_PROJECT_KEY, id);
    } else {
      localStorage.removeItem(ACTIVE_PROJECT_KEY);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiRequest<User>('/auth/me');
      setUser(me);
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(REFRESH_STORAGE_KEY);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await apiRequest<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    localStorage.setItem(REFRESH_STORAGE_KEY, res.refresh_token);
    setActiveProjectId(null);
    setUser(res.user);
    return res.user;
  };

  const register = async (fullName: string, email: string, password: string, role: string): Promise<User> => {
    const res = await apiRequest<TokenResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ full_name: fullName, email, password, role }),
    });
    localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    localStorage.setItem(REFRESH_STORAGE_KEY, res.refresh_token);
    setActiveProjectId(null);
    setUser(res.user);
    return res.user;
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem(REFRESH_STORAGE_KEY);
    try {
      await apiRequest('/auth/logout', {
        method: 'POST',
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    } catch {
      // clear client session even if token expired
    }
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(REFRESH_STORAGE_KEY);
    setUser(null);
    setActiveProjectId(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        activeProjectId,
        setActiveProjectId,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
