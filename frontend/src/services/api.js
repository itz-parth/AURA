const DEFAULT_API_BASE = import.meta.env.PROD
  ? "https://aura-n3yr.onrender.com"
  : "http://localhost:8000";

export const API_BASE = import.meta.env.VITE_API_BASE || DEFAULT_API_BASE;

let refreshTokenHandler = null;

export function setAuthHandlers({ refreshToken } = {}) {
  refreshTokenHandler = refreshToken || null;
}

export async function request(path, { method = "GET", body, token } = {}) {
  async function doFetch(authToken) {
    const headers = {};
    if (body) headers["Content-Type"] = "application/json";
    if (authToken) headers.Authorization = `Bearer ${authToken}`;
    return fetch(`${API_BASE}${path}`, {
      method,
      headers,
      credentials: "include",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  let res = await doFetch(token);
  if (
    res.status === 401 &&
    token &&
    refreshTokenHandler &&
    path !== "/auth/refresh" &&
    path !== "/auth/login"
  ) {
    const nextToken = await refreshTokenHandler();
    if (nextToken) {
      res = await doFetch(nextToken);
    }
  }
  return res;
}
