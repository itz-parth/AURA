import { createContext, useContext, useState, useEffect, useRef, useCallback } from "react";
import { initSocket, disconnectSocket } from "../socket";
import { API_BASE, setAuthHandlers } from "../services/api";

const AuthContext = createContext(null);

function isTokenExpired(jwt) {
  if (!jwt || typeof jwt !== "string") return true;
  try {
    const parts = jwt.split(".");
    if (parts.length !== 3) return true;
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
    const payload = JSON.parse(atob(padded));
    if (typeof payload?.exp !== "number") return true;
    return Date.now() >= payload.exp * 1000;
  } catch {
    return true;
  }
}

function toSafeUser(u) {
  if (!u || typeof u !== "object") return null;
  return {
    id: u.id,
    username: u.username,
  };
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("token"));
  const [authReady, setAuthReady] = useState(() => {
    const stored = localStorage.getItem("token");
    return Boolean(stored && !isTokenExpired(stored));
  });
  const [socket, setSocket] = useState(null);
  const refreshPromiseRef = useRef(null);
  const tokenRef = useRef(token);
  const [user, setUser] = useState(() => {
    try {
      return toSafeUser(JSON.parse(localStorage.getItem("user") || "null"));
    } catch {
      return null;
    }
  });

  useEffect(() => {
    tokenRef.current = token;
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
        if (data.id || data.username) {
          const safeUser = toSafeUser(data);
          setUser(safeUser);
          localStorage.setItem("user", JSON.stringify(safeUser));
          if (safeUser?.username) {
            localStorage.setItem("aura_username", safeUser.username);
          }
        }
        return data.access_token;
      } catch {
        if (tokenRef.current && isTokenExpired(tokenRef.current)) {
          logout();
        }
        return null;
      } finally {
        refreshPromiseRef.current = null;
      }
    })();
    return refreshPromiseRef.current;
  }, [logout]);

  useEffect(() => {
    setAuthHandlers({ refreshToken: refreshAccessToken });
    return () => setAuthHandlers({ refreshToken: null });
  }, [refreshAccessToken]);

  useEffect(() => {
    if (authReady) return;
    let active = true;
    refreshAccessToken().finally(() => {
      if (active) setAuthReady(true);
    });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    function handleStorage(e) {
      if (e.key === "token") {
        setToken(e.newValue);
      } else if (e.key === "user") {
        try {
          setUser(toSafeUser(JSON.parse(e.newValue || "null")));
        } catch {
          setUser(null);
        }
      } else if (e.key === null) {
        setToken(null);
        setUser(null);
      }
    }
    window.addEventListener("storage", handleStorage);
    return () => window.removeEventListener("storage", handleStorage);
  }, []);

  return (
    <AuthContext.Provider value={{ token, user, socket, authReady, refreshAccessToken, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
