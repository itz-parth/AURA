import { createContext, useContext, useState, useEffect, useRef, useCallback } from "react";
import { initSocket, disconnectSocket } from "../socket";
import { API_BASE } from "../services/api";

const AuthContext = createContext(null);

function toSafeUser(u) {
  if (!u || typeof u !== "object") return null;
  return {
    id: u.id,
    username: u.username,
  };
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("token"));
  const [socket, setSocket] = useState(null);
  const refreshPromiseRef = useRef(null);
  const [user, setUser] = useState(() => {
    try {
      return toSafeUser(JSON.parse(localStorage.getItem("user") || "null"));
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
    const safeUser = toSafeUser(u);
    setToken(t);
    setUser(safeUser);
    localStorage.setItem("token", t);
    localStorage.setItem("user", JSON.stringify(safeUser));
    if (safeUser?.username) {
      localStorage.setItem("aura_username", safeUser.username);
    }
  }, []);

  const logout = useCallback(() => {
    fetch(`${API_BASE}/auth/logout`, {
      method: "POST",
      credentials: "include",
    }).catch(() => {});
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
