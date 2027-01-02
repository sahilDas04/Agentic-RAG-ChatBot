import { useState } from "react";

import type {
  FormEvent,
  ReactNode,
} from "react";

import {
  API_BASE_URL,
  REQUIRE_API_TOKEN,
  setAccessToken,
} from "../services/api-auth";

interface AccessGateProps {
  children: ReactNode;
}

export default function AccessGate({
  children,
}: AccessGateProps) {

  const [token, setToken] = useState("");

  const [authenticated, setAuthenticated] = useState(
    !REQUIRE_API_TOKEN
  );

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    const candidate = token.trim();

    if (!candidate) {
      setError("Please enter your access token.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/documents`,
        {
          method: "GET",

          headers: {
            Authorization: `Bearer ${candidate}`,
          },

          cache: "no-store",

          redirect: "error",

          signal: AbortSignal.timeout(180000),
        }
      );

      if (
        response.status === 401 ||
        response.status === 403
      ) {
        setError("Invalid access token.");
        return;
      }

      if (!response.ok) {
        setError(
          "Backend unavailable. Please try again."
        );
        return;
      }

      setAccessToken(candidate);

      setToken("");

      setAuthenticated(true);

    } catch {
      setError(
        "Unable to connect to the backend. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  if (authenticated) {
    return <>{children}</>;
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-6 text-foreground">

      <div className="w-full max-w-md rounded-xl border bg-card p-8 text-card-foreground shadow-lg">

        <h1 className="mb-2 text-2xl font-semibold">
          Agentic RAG
        </h1>

        <p className="mb-6 text-sm text-muted-foreground">
          Enter your access token to connect
          securely to the AI workspace.
        </p>

        <form
          onSubmit={handleSubmit}
          className="space-y-4"
        >

          <label
            htmlFor="access-token"
            className="block text-sm font-medium"
          >
            Access token
          </label>

          <input
            id="access-token"
            type="password"
            value={token}
            onChange={(event) =>
              setToken(event.target.value)
            }
            placeholder="Enter your access token"
            autoComplete="off"
            required
            disabled={loading}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
          />

          {error && (
            <p
              role="alert"
              className="text-sm text-destructive"
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            {loading
              ? "Connecting..."
              : "Connect to workspace"}
          </button>

          {loading && (
            <p
              role="status"
              className="text-center text-xs text-muted-foreground"
            >
              The free cloud server may take a
              moment to wake up.
            </p>
          )}

        </form>

      </div>
    </main>
  );
}