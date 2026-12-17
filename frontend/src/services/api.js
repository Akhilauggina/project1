const BASE = import.meta.env.VITE_API_URL || "";
const TOKEN_KEY = "accessflow.token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function messageFrom(data) {
  if (!data) return "The request could not be completed.";
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => {
        const loc = (item.loc || []).filter((part) => part !== "body").join(" ");
        return loc ? `${loc}: ${item.msg}` : item.msg;
      })
      .join(" ");
  }
  return "The request could not be completed.";
}

export async function api(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = auth ? getToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("The server could not be reached. Check that the API is running.", 0);
  }
  if (response.status === 401 && auth && !path.startsWith("/api/auth/login") && !path.startsWith("/api/auth/register")) {
    setToken(null);
    window.dispatchEvent(new Event("accessflow:unauthorized"));
  }
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!response.ok) throw new ApiError(messageFrom(data), response.status);
  return data;
}

export async function apiBlob(path) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`${BASE}${path}`, { headers });
  } catch {
    throw new ApiError("The server could not be reached. Check that the API is running.", 0);
  }
  if (!response.ok) throw new ApiError("The file could not be downloaded.", response.status);
  return response.blob();
}
