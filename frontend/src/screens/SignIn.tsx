// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const { Check } = Icons;

const PRODUCT = "DiagnosAI";
const SCREEN = "Clinician sign-in";

export default function Screen() {
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [error, setError] = React.useState("");
  const [done, setDone] = React.useState(false);
  const frame = {
    border: `1px solid ${brand.accentColor}`,
    outline: `1px solid ${brand.primaryColor}`,
    outlineOffset: 3,
    borderRadius: brand.radius,
  };
  const caps = {
    fontFamily: brand.fontHeading,
    textTransform: "uppercase",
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

  function handleSubmit(e) {
    e.preventDefault();
    const trimmed = email.trim();
    if (!trimmed || password.length < 8) {
      setError(
        "Those details don't match an active clinician account. Check the email and password, then try again.",
      );
      return;
    }
    setError("");
    setDone(true);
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
        {done ? (
          <p role="status" className="mt-8 text-lg" style={caps}>
            Opening your worklist
          </p>
        ) : (
          <form className="mt-8 space-y-5 text-left" onSubmit={handleSubmit}>
            <p className="text-center text-[11px] leading-5" style={{ color: brand.neutralColor }}>
              Sign in to reach your risk-sorted worklist. Sessions end when you sign out and after
              20 minutes of inactivity.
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
              className="h-12 w-full text-xs"
              style={{
                ...caps,
                backgroundColor: brand.primaryColor,
                color: brand.accentColor,
                borderRadius: brand.radius,
              }}
            >
              Sign in
            </button>
          </form>
        )}
        <p
          className="mt-7 text-[10px] uppercase tracking-[0.25em]"
          style={{ color: brand.neutralColor }}
        >
          Clinician accounts are issued by your site admin —{" "}
          <button
            type="button"
            onClick={() => navigate("console")}
            className="underline underline-offset-4"
            style={{ color: brand.accentColor }}
          >
            running the demo?
          </button>
        </p>
      </main>
    </div>
  );
}
