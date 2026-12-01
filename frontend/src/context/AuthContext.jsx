import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import apiClient from "../api/client";
import * as authApi from "../api/auth";

/**
 * Who is signed in. On load it asks the API (GET /api/auth/me), which
 * reads the HttpOnly session cookie -- so a refresh or a new tab keeps
 * you signed in without anything stored in JavaScript.
 *
 * status: "loading" (first check in flight) | "authed" | "anon"
 */
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState("loading");

  const applyUser = useCallback((u) => {
    setUser(u);
    setStatus(u ? "authed" : "anon");
  }, []);

  const refresh = useCallback(async () => {
    try {
      applyUser(await authApi.fetchMe());
    } catch {
      applyUser(null);
    }
  }, [applyUser]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // If the session expires or is revoked mid-use, any API call comes
  // back 401: drop to signed-out so the route guard sends you to sign in.
  useEffect(() => {
    const id = apiClient.interceptors.response.use(
      (res) => res,
      (err) => {
        const url = err?.config?.url || "";
        if (err?.response?.status === 401 && !url.startsWith("/api/auth/")) applyUser(null);
        return Promise.reject(err);
      }
    );
    return () => apiClient.interceptors.response.eject(id);
  }, [applyUser]);

  const signIn = useCallback(async (email, password) => {
    const u = await authApi.signIn(email, password);
    applyUser(u);
    return u;
  }, [applyUser]);

  const signUp = useCallback(async (name, email, password) => {
    const u = await authApi.signUp(name, email, password);
    applyUser(u);
    return u;
  }, [applyUser]);

  const signOut = useCallback(async () => {
    try {
      await authApi.signOut();
    } finally {
      applyUser(null);
    }
  }, [applyUser]);

  const value = useMemo(
    () => ({ user, status, signIn, signUp, signOut, refresh }),
    [user, status, signIn, signUp, signOut, refresh]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
