"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest } from "../services/api";
import { UserSession } from "../types";

interface AuthContextValue {
  token: string | null;
  user: UserSession | null;
  isReady: boolean;
  loginWithToken: (newToken: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  token: null,
  user: null,
  isReady: false,
  loginWithToken: async () => {},
  logout: async () => {},
  refreshSession: async () => {},
});

const TOKEN_STORAGE_KEY = "yieldsense_token";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserSession | null>(null);
  const [isReady, setIsReady] = useState(false);

  const validateToken = useCallback(async (candidateToken: string) => {
    try {
      const me = await apiRequest<UserSession>("/me", { method: "GET" }, candidateToken);
      setToken(candidateToken);
      setUser(me);
      return true;
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setToken(null);
      setUser(null);
      return false;
    }
  }, []);

  useEffect(() => {
    const stored = typeof window !== "undefined" ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
    if (stored) {
      validateToken(stored).finally(() => setIsReady(true));
    } else {
      setIsReady(true);
    }
  }, [validateToken]);

  const loginWithToken = useCallback(
    async (newToken: string) => {
      localStorage.setItem(TOKEN_STORAGE_KEY, newToken);
      await validateToken(newToken);
    },
    [validateToken]
  );

  const logout = useCallback(async () => {
    if (token) {
      try {
        await apiRequest("/logout", { method: "POST" }, token);
      } catch {
        // Ignore network errors during logout cleanup
      }
    }
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, [token]);

  const refreshSession = useCallback(async () => {
    if (token) {
      await validateToken(token);
    }
  }, [token, validateToken]);

  return (
    <AuthContext.Provider value={{ token, user, isReady, loginWithToken, logout, refreshSession }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuthContext() {
  return useContext(AuthContext);
}
