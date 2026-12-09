/// <reference types="vite/client" />
// Without the reference above, `import.meta.env` is not typed and `tsc --noEmit` fails.
// `Middleware` itself comes from `api.use`'s own parameter type, not from importing
// `openapi-fetch` directly: lint restricts that import to src/api/client.ts.
import type { api } from "@/api/client";
type Middleware = Parameters<typeof api.use>[number];
//
// Where the API lives and who is calling it. The calls themselves go through the
// generated client in src/api/client.ts (`npm run gen:api`), never through fetch here.
//
// Set at build time: the platform bakes the deployed API URL into the frontend build.
// The fallback is the local backend so a bare `npm run dev` still points somewhere real.
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

// The shared bearer the deployed API expects (its SECRET_KEY): the project id, not a
// secret. The platform bakes the same value into both sides at deploy time, so
// authenticated calls work out of the box.
export const API_PROJECT_ID: string = import.meta.env.VITE_API_PROJECT_ID ?? "";

// The frontend and the API are on different origins once deployed, so sign-in cannot rely
// on a cookie coming back. `/auth/login` returns its token in the response body: the screen
// that signs in calls `setSessionToken` with it, and the client sends it as the bearer on
// every later call, ahead of the shared bearer. Guarded for a server render, where there
// is no `localStorage`.
const SESSION_TOKEN_KEY = "session_token";

export function getSessionToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(SESSION_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setSessionToken(token: string): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(SESSION_TOKEN_KEY, token);
  } catch {
    // Storage unavailable (private mode, quota): the session just won't persist.
  }
}

export function clearSessionToken(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(SESSION_TOKEN_KEY);
  } catch {
    // Nothing to clear if storage was never reachable.
  }
}

// AC-005 / AC-006: a protected request answers 401 once the session has expired from
// inactivity, been revoked, or belongs to an account an administrator has deactivated. The
// backend gives the same generic refusal for all three, so the frontend treats a 401 from
// any endpoint but `/auth/login` as "go back to sign-in": a wrong password on sign-in is
// also a 401, but is not a session expiring, so it is left to the sign-in screen itself.
const LOGIN_SCHEMA_PATH = "/auth/login";

export function createSessionExpiryMiddleware(onExpired: () => void): Middleware {
  return {
    onResponse({ response, schemaPath }) {
      if (response.status === 401 && schemaPath !== LOGIN_SCHEMA_PATH) {
        clearSessionToken();
        onExpired();
      }
      return response;
    },
  };
}
