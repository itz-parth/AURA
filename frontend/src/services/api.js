const DEFAULT_API_BASE = import.meta.env.PROD
  ? "https://aura-n3yr.onrender.com"
  : "http://localhost:8000";

export const API_BASE = import.meta.env.VITE_API_BASE || DEFAULT_API_BASE;

export async function request(path, { method = "GET", body, token } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    credentials: "include",
    body: body ? JSON.stringify(body) : undefined,
  });
  return res;
}
