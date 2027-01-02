export const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export const REQUIRE_API_TOKEN =
  import.meta.env.VITE_REQUIRE_API_TOKEN === "true";

let accessToken: string | null = null;

export function setAccessToken(token: string): void {
  accessToken = token.trim() || null;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function clearAccessToken(): void {
  accessToken = null;
}
