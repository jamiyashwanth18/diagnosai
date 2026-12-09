import React from "react";

import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { setSessionToken } from "@/lib/api";
import { api } from "@/api/client";

const PRODUCT = "DiagnosAI";
const SCREEN = "Clinician sign-in";

// AC-002 / NFR-006: one fixed message for every failed sign-in, whatever the cause, so it
// never tells an attacker whether the email belongs to a registered account.
const GENERIC_ERROR =
  "Those details don't match an active clinician account. Check the email and password, then try again.";

export default function Screen() {
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [error, setError] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const frame = {
    border: `1px solid ${brand.accentColor}`,
    outline: `1px solid ${brand.primaryColor}`,
    outlineOffset: 3,
    borderRadius: brand.radius,
  };
  const caps = {
    fontFamily: brand.fontHeading,
    textTransform: "uppercase" as const,
    letterSpacing: "0.3em",
  };
  const rule = (
    <div aria-hidden className="flex items-center gap-3">
      <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
      <span className="text-xs" style={{ color: brand.accentColor }}>
        ◆
      </span>
      <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
    </div>
  );

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    const { data, error: loginError } = await api.POST("/auth/login", {
      body: { email: email.trim(), password },
    });
    setBusy(false);
    if (loginError || !data) {
      setError(GENERIC_ERROR);
      return;
    }
    // AC-001: on a correct sign-in, keep the token and go to the risk-sorted worklist.
    setSessionToken(data.token);
    navigate("worklist");
  }

  return (
    <div
      className="flex min-h-screen items-center justify-center px-6"
      style={{ color: brand.primaryColor, fontFamily: brand.fontBody }}
    >
      <main className="w-full max-w-md p-10 text-center" style={frame}>
        <p aria-hidden className="text-sm tracking-[0.5em]" style={{ color: brand.accentColor }}>
          ◆ ◆ ◆
        </p>
        <h1 className="mt-4 text-2xl" style={caps}>
          {PRODUCT}
        </h1>
        <p
          className="mt-2 text-[10px] uppercase tracking-[0.35em]"
          style={{ color: brand.neutralColor }}
        >
          {SCREEN}
        </p>
        <div className="mt-6">{rule}</div>
        <form className="mt-8 space-y-5 text-left" onSubmit={handleSubmit}>
          <p className="text-center text-[11px] leading-5" style={{ color: brand.neutralColor }}>
            Sign in to reach your risk-sorted worklist. Sessions end when you sign out and after 20
            minutes of inactivity.
          </p>
          {error ? (
            <p
              role="alert"
              className="px-3 py-2 text-center text-[11px] leading-5"
              style={{
                border: `1px solid ${brand.primaryColor}`,
                borderRadius: brand.radius,
                color: brand.primaryColor,
              }}
            >
              {error}
            </p>
          ) : null}
          <div className="space-y-2">
            <label
              htmlFor="ga-email"
              className="block text-[10px] uppercase tracking-[0.25em]"
              style={{ color: brand.neutralColor }}
            >
              Work email
            </label>
            <input
              id="ga-email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="h-11 w-full bg-transparent px-3 text-center text-sm outline-none"
              style={{
                border: `1px solid ${brand.accentColor}`,
                borderRadius: brand.radius,
                color: brand.primaryColor,
              }}
            />
          </div>
          <div className="space-y-2">
            <label
              htmlFor="ga-password"
              className="block text-[10px] uppercase tracking-[0.25em]"
              style={{ color: brand.neutralColor }}
            >
              Password
            </label>
            <input
              id="ga-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-11 w-full bg-transparent px-3 text-center text-sm outline-none"
              style={{
                border: `1px solid ${brand.accentColor}`,
                borderRadius: brand.radius,
                color: brand.primaryColor,
              }}
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="h-12 w-full text-xs"
            style={{
              ...caps,
              backgroundColor: brand.primaryColor,
              color: brand.accentColor,
              borderRadius: brand.radius,
            }}
          >
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </main>
    </div>
  );
}
