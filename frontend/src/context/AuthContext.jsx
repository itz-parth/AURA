import { createContext, useContext, useState, useEffect, useRef, useCallback } from "react";
import { initSocket, disconnectSocket } from "../socket";
import { API_BASE } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("token"));
  const [socket, setSocket] = useState(null);
  const refreshPromiseRef = useRef(null);
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "null");
    } catch {
      return null;
    }
  });

  useEffect(() => {
    if (token) {
      setSocket(initSocket(token));
    } else {
      disconnectSocket();
      setSocket(null);
    }
  }, [token]);

  const login = useCallback((t, u) => {
    setToken(t);
    setUser(u);
    localStorage.setItem("token", t);
    localStorage.setItem("user", JSON.stringify(u));
    if (u?.username) {
      localStorage.setItem("aura_username", u.username);
    }
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    localStorage.removeItem("aura_username");
  }, []);

  const refreshAccessToken = useCallback(async () => {
    if (refreshPromiseRef.current) {
      return refreshPromiseRef.current;
    }
    refreshPromiseRef.current = (async () => {
      try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
          method: "POST",
          credentials: "include",
        });
        if (!res.ok) {
          logout();
          return null;
        }
        const data = await res.json();
        if (!data?.access_token) {
          logout();
          return null;
        }
        setToken(data.access_token);
        localStorage.setItem("token", data.access_token);
        return data.access_token;
      } catch {
        return null;
      } finally {
        refreshPromiseRef.current = null;
      }
    })();
    return refreshPromiseRef.current;
  }, [logout]);

  return (
    <AuthContext.Provider value={{ token, user, socket, refreshAccessToken, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
