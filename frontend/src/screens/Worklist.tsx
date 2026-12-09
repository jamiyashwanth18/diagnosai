// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { clearSessionToken } from "@/lib/api";
import { api } from "@/api/client";
import { DataTable } from "@/blocks";

const { Button } = UI;

const { Check, ChevronRight, Clock, Filter, AlertCircle } = Icons;

const CLINICIAN = { name: "Dr. Elaine Whitaker", role: "Rheumatology, Mercy Ridge Health" };

const TIER_ORDER = ["High", "Moderate", "Low", "Insufficient history"];

const PATIENTS = [
  {
    id: "hero-01",
    patient: "Marcus Ellery Hale",
    persona: "hero-01",
    tier: "High",
    reason: "Four back-pain visits and a positive HLA-B27 never read together",
    history: "9 years, 4 sources",
  },
  {
    id: "hero-04",
    patient: "Dana Okonkwo",
    persona: "hero-04",
    tier: "High",
    reason: "Recurrent anterior uveitis alongside night pain since March 2021",
    history: "6 years, 3 sources",
  },
  {
    id: "hero-02",
    patient: "Priya Raghunathan",
    persona: "hero-02",
    tier: "Moderate",
    reason: "Morning stiffness and NSAID response carried under a fibromyalgia label",
    history: "7 years, 5 sources",
  },
  {
    id: "hero-03",
    patient: "Tomas Lindqvist",
    persona: "hero-03",
    tier: "Moderate",
    reason: "SI-joint changes reported as osteitis condensans ilii, alternative named",
    history: "4 years, 2 sources",
  },
  {
    id: "cohort-0142",
    patient: "Bernadette Oyelaran",
    persona: "cohort-0142",
    tier: "Moderate",
    reason: "Inflammatory back pain in two clinic notes, no imaging on file",
    history: "5 years, 3 sources",
  },
  {
    id: "hero-06",
    patient: "Renata Guzman",
    persona: "hero-06",
    tier: "Low",
    reason: "Widespread pain without inflammatory pattern or NSAID response",
    history: "8 years, 4 sources",
  },
  {
    id: "hero-07",
    patient: "Alan Petrocelli",
    persona: "hero-07",
    tier: "Low",
    reason: "Lowered after negative HLA-B27, CRP and SI-joint MRI on 27 Nov",
    history: "6 years, 3 sources",
  },
  {
    id: "hero-05",
    patient: "Yusuf Demir",
    persona: "hero-05",
    tier: "Insufficient history",
    reason: "Two reachable encounters, no labs or imaging to score against",
    history: "11 months, 1 source",
  },
];

const COLUMNS = [
  { key: "patient", label: "Patient" },
  { key: "persona", label: "Persona" },
  { key: "tier", label: "Risk tier" },
  { key: "reason", label: "Why this tier" },
  { key: "history", label: "History reachable" },
];

const SORTED = PATIENTS.slice().sort(
  (a, b) => TIER_ORDER.indexOf(a.tier) - TIER_ORDER.indexOf(b.tier),
);

const REFRESH_TIMES = ["09:04", "09:38", "10:12"];

export default function Screen() {
  const navigate = useNavigate();
  const [tier, setTier] = React.useState("all");
  const [tableState, setTableState] = React.useState("ready");
  const [failed, setFailed] = React.useState(false);
  const [stamp, setStamp] = React.useState("08:12");
  const [confirmOut, setConfirmOut] = React.useState(false);
  const [secondsLeft, setSecondsLeft] = React.useState(892);
  const [expired, setExpired] = React.useState(false);
  const attempts = React.useRef(0);
  const successes = React.useRef(0);
  const timer = React.useRef(null);
  const cancelRef = React.useRef(null);

  React.useEffect(() => () => clearTimeout(timer.current), []);

  // AC-004: sign-out ends the session server-side and clears it locally, so reaching any
  // clinician screen again needs a fresh sign-in.
  const signOut = async () => {
    await api.POST("/auth/logout", {});
    clearSessionToken();
    navigate("sign-in");
  };

  React.useEffect(() => {
    if (expired) return undefined;
    const i = setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(i);
  }, [expired]);

  React.useEffect(() => {
    if (secondsLeft === 0) setExpired(true);
  }, [secondsLeft]);

  React.useEffect(() => {
    if (!confirmOut) return undefined;
    if (cancelRef.current) cancelRef.current.focus();
    const onKey = (e) => {
      if (e.key === "Escape") setConfirmOut(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [confirmOut]);

  const ink = brand.primaryColor;
  const gild = brand.accentColor;
  const quiet = brand.neutralColor;
  const paper = brand.backgroundColor;

  const refresh = () => {
    attempts.current += 1;
    const n = attempts.current;
    setFailed(false);
    setTableState("loading");
    setSecondsLeft(900);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      setTableState("ready");
      if (n === 2) {
        setFailed(true);
      } else {
        const t = REFRESH_TIMES[Math.min(successes.current, REFRESH_TIMES.length - 1)];
        successes.current += 1;
        setStamp(t);
      }
    }, 900);
  };

  const rows = tier === "all" ? SORTED : SORTED.filter((r) => r.tier === tier);
  const counts = TIER_ORDER.map((t) => ({
    key: t,
    count: SORTED.filter((r) => r.tier === t).length,
  }));
  const mmss =
    String(Math.floor(secondsLeft / 60)).padStart(2, "0") +
    ":" +
    String(secondsLeft % 60).padStart(2, "0");
  const warning = secondsLeft <= 120;

  const frame = (children, key) => (
    <div key={key} className="p-[3px]" style={{ border: "1px solid " + ink }}>
      <div style={{ border: "1px solid " + gild }}>{children}</div>
    </div>
  );

  const Rule = () => (
    <div className="flex items-center gap-3" aria-hidden="true">
      <span className="flex-1">
        <span className="block h-px" style={{ backgroundColor: gild }} />
        <span className="mt-[3px] block h-px" style={{ backgroundColor: ink, opacity: 0.3 }} />
      </span>
      <span className="inline-block h-2 w-2 rotate-45" style={{ backgroundColor: gild }} />
      <span className="flex-1">
        <span className="block h-px" style={{ backgroundColor: gild }} />
        <span className="mt-[3px] block h-px" style={{ backgroundColor: ink, opacity: 0.3 }} />
      </span>
    </div>
  );

  const focusable = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";

  if (expired) {
    return (
      <div
        className="mx-auto max-w-xl px-4 py-16"
        style={{ fontFamily: brand.fontBody, color: ink }}
      >
        {frame(
          <div className="px-8 py-12 text-center" style={{ backgroundColor: paper }}>
            <Clock size={22} aria-hidden="true" className="mx-auto" />
            <h1
              className="mt-6 text-2xl uppercase tracking-[0.3em]"
              style={{ fontFamily: brand.fontHeading }}
            >
              Session timed out
            </h1>
            <div className="my-6">
              <Rule />
            </div>
            <p className="mx-auto max-w-sm text-base leading-relaxed">
              The worklist locked after 15 minutes without activity. Patient records stay closed
              until you sign in again. Nothing you were reading was sent anywhere.
            </p>
            <Button
              className={"mt-8 h-11 px-8 uppercase tracking-[0.2em] " + focusable}
              style={{
                backgroundColor: ink,
                color: gild,
                borderRadius: 0,
                outlineColor: ink,
                fontFamily: brand.fontHeading,
              }}
              onClick={() => {
                clearSessionToken();
                navigate("sign-in");
              }}
            >
              Sign in again
            </Button>
          </div>,
        )}
      </div>
    );
  }

  return (
    <div
      className="mx-auto max-w-6xl px-4 pb-16 pt-6 sm:px-6"
      style={{ fontFamily: brand.fontBody, color: ink }}
    >
      <style>{`
        @keyframes dz-in { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
        .dz-in { animation: dz-in 220ms ease-out both; }
        @media (prefers-reduced-motion: reduce) { .dz-in { animation: none; } }
      `}</style>

      <div
        className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 pb-4"
        style={{ borderBottom: "1px solid " + gild }}
      >
        <p className="text-sm">
          Signed in as <span className="font-semibold">{CLINICIAN.name}</span>
          <span style={{ color: quiet }}>{" — " + CLINICIAN.role}</span>
        </p>
        <div className="flex items-center gap-4">
          <p
            className="flex items-center gap-2 text-sm"
            style={{ color: warning ? ink : quiet, fontVariantNumeric: "tabular-nums" }}
          >
            <Clock size={14} aria-hidden="true" />
            <span>
              {warning ? "Locks in " : "Inactivity lock in "}
              <span className="font-semibold">{mmss}</span>
            </span>
          </p>
          <Button
            variant="ghost"
            className={"h-11 px-4 text-sm uppercase tracking-[0.18em] " + focusable}
            style={{
              borderRadius: 0,
              color: ink,
              outlineColor: ink,
              fontFamily: brand.fontHeading,
            }}
            onClick={() => setConfirmOut(true)}
          >
            Sign out
          </Button>
        </div>
      </div>

      <header className="pt-10 text-center">
        <h1
          className="text-[26px] uppercase leading-tight tracking-[0.3em] sm:text-3xl"
          style={{ fontFamily: brand.fontHeading }}
        >
          Risk-sorted worklist
        </h1>
        <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed" style={{ color: quiet }}>
          Eight patients scored by the axSpA condition pack, highest tier first. Open a row for the
          case summary behind the tier.
        </p>
        <div className="mx-auto mt-6 max-w-sm">
          <Rule />
        </div>
      </header>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-4">
        <h2
          className="text-xs uppercase tracking-[0.22em]"
          style={{ fontFamily: brand.fontHeading }}
        >
          Triage by tier
        </h2>
        {tier !== "all" ? (
          <Button
            variant="ghost"
            className={"h-11 px-3 text-sm underline " + focusable}
            style={{ borderRadius: 0, color: ink, outlineColor: ink }}
            onClick={() => setTier("all")}
          >
            Show all 8 patients
          </Button>
        ) : null}
      </div>

      <div
        role="group"
        aria-label="Filter the worklist by risk tier"
        className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4"
      >
        {counts.map((t) => {
          const on = tier === t.key;
          return (
            <button
              key={t.key}
              type="button"
              aria-pressed={on}
              onClick={() => setTier(on ? "all" : t.key)}
              className={"p-[3px] text-left transition-colors duration-150 " + focusable}
              style={{ border: "1px solid " + (on ? ink : "transparent"), outlineColor: ink }}
            >
              <span
                className="flex h-full items-end justify-between gap-2 px-4 py-4"
                style={{
                  border: "1px solid " + gild,
                  backgroundColor: on ? ink : "transparent",
                  color: on ? paper : ink,
                }}
              >
                <span className="flex items-center gap-2">
                  {on ? <Check size={14} aria-hidden="true" /> : null}
                  <span
                    className="text-[11px] uppercase leading-snug tracking-[0.16em]"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    {t.key}
                  </span>
                </span>
                <span
                  className="text-2xl leading-none"
                  style={{ fontVariantNumeric: "tabular-nums" }}
                >
                  {t.count}
                </span>
              </span>
            </button>
          );
        })}
      </div>

      {confirmOut ? (
        <div
          role="alertdialog"
          aria-label="Confirm sign out"
          className="dz-in mt-6 flex flex-wrap items-center justify-between gap-4 px-5 py-4"
          style={{ border: "1px solid " + ink, backgroundColor: "rgba(18,32,28,0.04)" }}
        >
          <p className="max-w-lg text-sm leading-relaxed">
            Sign out now? Your session ends immediately and the worklist closes until you sign in
            again.
          </p>
          <span className="flex gap-2">
            <Button
              ref={cancelRef}
              variant="secondary"
              className={"h-11 px-5 text-sm " + focusable}
              style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
              onClick={() => setConfirmOut(false)}
            >
              Stay signed in
            </Button>
            <Button
              className={"h-11 px-5 text-sm uppercase tracking-[0.18em] " + focusable}
              style={{
                backgroundColor: ink,
                color: gild,
                borderRadius: 0,
                outlineColor: ink,
                fontFamily: brand.fontHeading,
              }}
              onClick={signOut}
            >
              Sign out
            </Button>
          </span>
        </div>
      ) : null}

      {failed ? (
        <div
          role="alert"
          className="dz-in mt-6 flex flex-wrap items-start justify-between gap-4 px-5 py-4"
          style={{ border: "1px solid " + ink }}
        >
          <p className="flex max-w-xl items-start gap-3 text-sm leading-relaxed">
            <AlertCircle size={16} aria-hidden="true" className="mt-[2px] shrink-0" />
            <span>
              The scoring service did not answer (503). The worklist below is still the run from{" "}
              {stamp}, so tiers may have moved since. Nothing has been lost.
            </span>
          </p>
          <Button
            variant="secondary"
            className={"h-11 px-5 text-sm " + focusable}
            style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
            onClick={refresh}
          >
            Try again
          </Button>
        </div>
      ) : null}

      <div className="mt-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2
            className="text-xs uppercase tracking-[0.22em]"
            style={{ fontFamily: brand.fontHeading }}
          >
            {tier === "all" ? "All patients" : tier + " tier"}
          </h2>
          <p className="mt-2 text-sm" style={{ color: quiet, fontVariantNumeric: "tabular-nums" }}>
            {tableState === "loading"
              ? "Asking the worklist service for fresh scores."
              : (failed ? "Stale: scores from " : "Scores from ") +
                stamp +
                " today, " +
                rows.length +
                (rows.length === 1 ? " patient shown" : " patients shown")}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            className={"h-11 px-5 text-sm " + focusable}
            style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
            onClick={refresh}
            disabled={tableState === "loading"}
          >
            {tableState === "loading" ? "Refreshing scores" : "Refresh scores"}
          </Button>
          <Button
            className={"h-11 px-6 text-sm uppercase tracking-[0.2em] " + focusable}
            style={{
              backgroundColor: ink,
              color: gild,
              borderRadius: 0,
              outlineColor: ink,
              fontFamily: brand.fontHeading,
            }}
            onClick={() => navigate("case-summary")}
          >
            Open top case: Marcus Hale
          </Button>
        </div>
      </div>

      <div className="mt-4" style={{ fontVariantNumeric: "tabular-nums" }}>
        {frame(
          <DataTable
            columns={COLUMNS}
            rows={rows}
            searchKeys={["patient", "persona", "reason"]}
            pageSize={5}
            state={tableState}
            emptyText={
              tier === "all"
                ? "No patient on this worklist matches that search. Clear the search box to see all eight."
                : "No patient sits in the " +
                  tier +
                  " tier right now. Choose another tier or show all eight."
            }
            onRowClick={() => navigate("case-summary")}
          />,
        )}
      </div>

      <p className="mt-6 text-sm leading-relaxed" style={{ color: quiet }}>
        Tiers come from the ASAS/SPARTAN rules plus the loaded model artifact. Insufficient history
        is never scored as Low. DiagnosAI supports your decision: it does not diagnose, order tests,
        schedule care or bill.
      </p>

      <div className="mt-6 flex flex-wrap items-center gap-2 text-sm">
        <span style={{ color: quiet }}>Preparing a demo dataset?</span>
        <Button
          variant="ghost"
          className={"h-11 px-3 text-sm underline " + focusable}
          style={{ borderRadius: 0, color: ink, outlineColor: ink }}
          onClick={() => navigate("console")}
        >
          Open the demo and data console
          <ChevronRight size={14} aria-hidden="true" />
        </Button>
      </div>
    </div>
  );
}
