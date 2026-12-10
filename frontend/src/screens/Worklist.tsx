// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { clearSessionToken } from "@/lib/api";
import { api } from "@/api/client";
import { DataTable } from "@/blocks";

const { Button } = UI;

const { Clock, AlertCircle } = Icons;

const CLINICIAN = { name: "Dr. Elaine Whitaker", role: "Rheumatology, Mercy Ridge Health" };

// AC-053: a fixed number of patients shown per page.
const PAGE_SIZE = 10;

const COLUMNS = [
  { key: "patientId", label: "Patient" },
  { key: "tier", label: "Risk tier" },
  { key: "reason", label: "Why this tier" },
  { key: "historyReachable", label: "History reachable" },
];

function toRow(row) {
  return {
    id: row.patientId,
    patientId: row.patientId,
    tier: row.tier,
    reason: row.reason,
    historyReachable: row.historyReachable,
  };
}

export default function Screen() {
  const navigate = useNavigate();
  const [confirmOut, setConfirmOut] = React.useState(false);
  const [secondsLeft, setSecondsLeft] = React.useState(892);
  const [expired, setExpired] = React.useState(false);
  const cancelRef = React.useRef(null);

  // AC-050, AC-051, AC-053: the worklist page itself, fetched from the worklist service.
  const [page, setPage] = React.useState(1);
  const [status, setStatus] = React.useState("loading");
  const [rows, setRows] = React.useState([]);
  const [insufficientRows, setInsufficientRows] = React.useState([]);
  const [total, setTotal] = React.useState(0);

  const load = React.useCallback((requestedPage) => {
    setStatus("loading");
    (async () => {
      const { data, error } = await api.GET("/worklist", {
        params: { query: { page: requestedPage, page_size: PAGE_SIZE } },
      });
      if (error || !data) {
        setStatus("error");
        return;
      }
      setRows(data.rows.map(toRow));
      setInsufficientRows(data.insufficientHistory.map(toRow));
      setTotal(data.total);
      setPage(data.page);
      setStatus("ready");
    })();
  }, []);

  React.useEffect(() => {
    load(1);
  }, [load]);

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

  const mmss =
    String(Math.floor(secondsLeft / 60)).padStart(2, "0") +
    ":" +
    String(secondsLeft % 60).padStart(2, "0");
  const warning = secondsLeft <= 120;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const openCase = () => navigate("case-summary");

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
          Patients sorted by risk tier, High first. Open a row for the case summary behind the tier.
        </p>
        <div className="mx-auto mt-6 max-w-sm">
          <Rule />
        </div>
      </header>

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

      {status === "error" ? (
        <div
          role="alert"
          className="dz-in mt-6 flex flex-wrap items-start justify-between gap-4 px-5 py-4"
          style={{ border: "1px solid " + ink }}
        >
          <p className="flex max-w-xl items-start gap-3 text-sm leading-relaxed">
            <AlertCircle size={16} aria-hidden="true" className="mt-[2px] shrink-0" />
            <span>The worklist did not load. Nothing has been lost.</span>
          </p>
          <Button
            variant="secondary"
            className={"h-11 px-5 text-sm " + focusable}
            style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
            onClick={() => load(page)}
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
            Ranked tiers
          </h2>
          <p className="mt-2 text-sm" style={{ color: quiet, fontVariantNumeric: "tabular-nums" }}>
            {status === "loading"
              ? "Asking the worklist service for the ranked tiers."
              : total + (total === 1 ? " patient ranked" : " patients ranked")}
          </p>
        </div>
        <Button
          variant="secondary"
          className={"h-11 px-5 text-sm " + focusable}
          style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
          onClick={() => load(page)}
          disabled={status === "loading"}
        >
          {status === "loading" ? "Refreshing" : "Refresh"}
        </Button>
      </div>

      <div className="mt-4" style={{ fontVariantNumeric: "tabular-nums" }}>
        {frame(
          <DataTable
            columns={COLUMNS}
            rows={rows}
            pageSize={1000}
            state={status === "error" ? "ready" : status}
            emptyText="No patient has been scored into a ranked tier yet."
            onRowClick={openCase}
          />,
        )}
      </div>

      {status === "ready" ? (
        <nav
          aria-label="Worklist pages"
          className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm"
          style={{ color: quiet }}
        >
          <span>
            Page {page} of {totalPages}
          </span>
          <span className="flex gap-2">
            <Button
              variant="secondary"
              className={"h-9 px-4 text-sm " + focusable}
              style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
              disabled={page <= 1}
              onClick={() => load(page - 1)}
            >
              Previous
            </Button>
            <Button
              variant="secondary"
              className={"h-9 px-4 text-sm " + focusable}
              style={{ borderRadius: 0, borderColor: ink, color: ink, outlineColor: ink }}
              disabled={page >= totalPages}
              onClick={() => load(page + 1)}
            >
              Next
            </Button>
          </span>
        </nav>
      ) : null}

      <div className="mt-10">
        <h2
          className="text-xs uppercase tracking-[0.22em]"
          style={{ fontFamily: brand.fontHeading }}
        >
          Insufficient history
        </h2>
        <p className="mt-2 text-sm leading-relaxed" style={{ color: quiet }}>
          Patients with not enough reachable history to score sit here, in their own state, never
          mixed into the ranked tiers above and never scored as Low.
        </p>
        <div className="mt-4" style={{ fontVariantNumeric: "tabular-nums" }}>
          {frame(
            <DataTable
              columns={COLUMNS.filter((c) => c.key !== "tier")}
              rows={insufficientRows}
              pageSize={1000}
              state={status === "error" ? "ready" : status}
              emptyText="No patient is currently in the insufficient-history state."
              onRowClick={openCase}
            />,
          )}
        </div>
      </div>

      <p className="mt-6 text-sm leading-relaxed" style={{ color: quiet }}>
        Tiers come from the ASAS/SPARTAN rules plus the loaded model artifact. Insufficient history
        is never scored as Low. DiagnosAI supports your decision: it does not diagnose, order tests,
        schedule care or bill.
      </p>
    </div>
  );
}
