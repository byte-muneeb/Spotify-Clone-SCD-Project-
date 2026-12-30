import { useAuthStore } from "../stores/authStore";
import { ApiError } from "../types/common";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/$/, "");
const GET_TTL_MS = 25_000;
const getCache = new Map<string, { ts: number; data: unknown }>();
const inFlight = new Map<string, Promise<unknown>>();

export function invalidateApiCache(prefix?: string): void {
  if (!prefix) { getCache.clear(); return; }
  for (const key of Array.from(getCache.keys())) {
    if (key.includes(prefix)) getCache.delete(key);
  }
}

async function execFetch<T>(path: string, options: RequestInit, token: string | null): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (response.status === 204) return undefined as T;

  const text = await response.text();
  const body = text ? (JSON.parse(text) as Record<string, unknown>) : {};
  if (!response.ok) {
    const retry = response.headers.get("Retry-After");
    throw new ApiError(
      response.status,
      typeof body.error_code === "string" ? body.error_code : "API_ERROR",
      typeof body.message === "string" ? body.message : `Request failed (${response.status}).`,
      retry ? Number(retry) : undefined,
    );
  }
  return body as T;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  requireAuth = true,
): Promise<T> {
  const token = requireAuth ? useAuthStore.getState().accessToken : null;
  const method = (options.method ?? "GET").toUpperCase();
  if (method !== "GET") {
    getCache.clear();
    return execFetch<T>(path, options, token);
  }
  const cacheKey = `${token?.slice(-12) ?? "anon"}:${path}`;
  const cached = getCache.get(cacheKey);
  if (cached && Date.now() - cached.ts < GET_TTL_MS) return cached.data as T;

  const existing = inFlight.get(cacheKey);
  if (existing) return existing as Promise<T>;

  const req = execFetch<T>(path, options, token)
    .then((data) => { getCache.set(cacheKey, { ts: Date.now(), data }); return data; })
    .finally(() => { inFlight.delete(cacheKey); });
  inFlight.set(cacheKey, req);
  return req;
}
