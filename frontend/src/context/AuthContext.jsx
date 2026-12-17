import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, setToken, getToken } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function restore() {
      if (!getToken()) {
        if (active) setLoading(false);
        return;
      }
      try {
        const me = await api("/api/auth/me");
        if (active) setUser(me);
      } catch {
        setToken(null);
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }
    restore();
    const onUnauthorized = () => setUser(null);
    window.addEventListener("accessflow:unauthorized", onUnauthorized);
    return () => {
      active = false;
      window.removeEventListener("accessflow:unauthorized", onUnauthorized);
    };
  }, []);

  const login = async (email, password) => {
    const result = await api("/api/auth/login", { method: "POST", body: { email, password }, auth: false });
    setToken(result.access_token);
    setUser(result.user);
    return result.user;
  };

  const register = async (fullName, email, password) => {
    const result = await api("/api/auth/register", {
      method: "POST",
      body: { full_name: fullName, email, password },
      auth: false,
    });
    setToken(result.access_token);
    setUser(result.user);
    return result.user;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
  };

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
