// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";
import { useLocation } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";

const { Button, Badge } = UI;

const { Check, Edit, ArrowLeft, AlertCircle } = Icons;

// Symptom intake (route: intake) - US-009, US-010
// One question per screen, 'why we ask' on each, answers retained, stored as "You told us".
// No risk score, no tier, no named likely disease anywhere in this experience.

const PERSONA = { name: "Marcus Oyelaran", identifier: "hero-01" };

const REGIONS = [
  { k: "neck", label: "Neck", col: 2 },
  { k: "chest", label: "Chest wall and ribs", col: 2 },
  { k: "upper_back", label: "Upper back", col: 2 },
  { k: "left_hip", label: "Left hip and buttock", col: 1 },
  { k: "lower_back", label: "Lower back", col: 2 },
  { k: "right_hip", label: "Right hip and buttock", col: 3 },
  { k: "left_heel", label: "Left heel", col: 1 },
  { k: "right_heel", label: "Right heel", col: 3 },
];

const QUESTIONS = [
  {
    key: "morning_stiffness",
    short: "Morning stiffness",
    type: "single",
    title: "After you wake up, how long does your back stay stiff?",
    why: "Stiffness that hangs around after you get up follows a different pattern from stiffness that eases in a minute or two. The clock tells your clinician more than the ache does.",
    options: [
      "Less than 15 minutes",
      "15 to 30 minutes",
      "30 to 60 minutes",
      "More than an hour",
      "It changes a lot week to week",
    ],
  },
  {
    key: "night_pain",
    short: "Night pain",
    type: "single",
    title:
      "In the last three months, how often has back pain woken you in the second half of the night?",
    why: "Pain that wakes you around three in the morning and settles once you move about is worth writing down. Most people never think to mention it in a 12 minute visit.",
    options: ["Never", "A few nights a month", "Most weeks", "Most nights", "I am not sure"],
  },
  {
    key: "nsaid_response",
    short: "Anti-inflammatory response",
    type: "single",
    title: "When you take ibuprofen or naproxen for this pain, what happens?",
    why: "How the pain answers an anti-inflammatory is a detail that rarely reaches your chart, and it is one of the first things a specialist asks about.",
    options: [
      "It clears, or nearly clears, within two days",
      "It takes the edge off",
      "Nothing really changes",
      "I have not taken either for this pain",
    ],
  },
  {
    key: "family_history",
    short: "Family history",
    type: "multi",
    title: "Has a blood relative ever been told they have any of these?",
    helper: "Choose every one that applies.",
    why: "Several of these travel in families. Knowing what a parent, sibling or child was told saves your clinician a whole round of questions.",
    options: [
      "Psoriasis",
      "Crohn's disease or colitis",
      "Iritis or uveitis, inflammation in the eye",
      "Arthritis of the spine",
      "None that I know of",
      "I am not sure",
    ],
    exclusive: ["None that I know of", "I am not sure"],
  },
  {
    key: "body_map",
    short: "Where it sits",
    type: "body",
    title: "Where have you felt the pain or stiffness in the last three months?",
    helper: "Tap every area that fits. You can change this later.",
    why: "Where it sits, and whether it swaps from one side to the other, reads differently from pain that stays in one spot all year.",
  },
];

const COL = { 1: "col-start-1", 2: "col-start-2", 3: "col-start-3" };

export default function Screen() {
  const navigate = useNavigate();
  const location = useLocation();
  // The patient id travels with the navigation from the persona pick (PersonaSelect,
  // AC-008), the same way it reaches the health story screen; the demo patient is the
  // fallback when the screen is opened directly, as from the side menu.
  const patientId = location.state?.patientId || "patient-1";
  const [step, setStep] = React.useState(0);
  const [answers, setAnswers] = React.useState({});
  const [error, setError] = React.useState("");
  const [status, setStatus] = React.useState("idle"); // idle | saving | error | done
  const headingRef = React.useRef(null);

  React.useEffect(() => {
    if (headingRef.current) headingRef.current.focus();
  }, [step, status]);

  // AC-026: the completed intake is submitted in one call, stored as patient-reported
  // data tagged "You told us" and added to the timeline.
  React.useEffect(() => {
    if (status !== "saving") return undefined;
    let cancelled = false;
    api
      .POST("/patients/{patient_id}/intake", {
        params: { path: { patient_id: patientId } },
        body: {
          stiffness: answers.morning_stiffness,
          nightPain: answers.night_pain,
          nsaidResponse: answers.nsaid_response,
          familyHistory: Array.isArray(answers.family_history)
            ? answers.family_history.join(", ")
            : answers.family_history,
          bodyMap: Array.isArray(answers.body_map) ? answers.body_map.join(", ") : answers.body_map,
        },
      })
      .then(({ error: submitError }) => {
        if (cancelled) return;
        setStatus(submitError ? "error" : "done");
      });
    return () => {
      cancelled = true;
    };
  }, [status, patientId, answers]);

  const hairline = brand.primaryColor + "26";
  const muted = { color: brand.primaryColor, opacity: 0.74 };
  const frame = {
    border: "1px solid " + brand.accentColor,
    boxShadow: "0 0 0 3px " + brand.backgroundColor + ", 0 0 0 4px " + brand.primaryColor,
  };

  const q = QUESTIONS[step];
  const filled = (a) => (Array.isArray(a) ? a.length > 0 : Boolean(a));
  const answered = QUESTIONS.filter((x) => filled(answers[x.key])).length;

  const setSingle = (key, value) => {
    setAnswers((prev) => ({ ...prev, [key]: value }));
    setError("");
  };

  const toggleMulti = (key, value, exclusive) => {
    setAnswers((prev) => {
      const cur = prev[key] || [];
      let next;
      if (exclusive && exclusive.indexOf(value) > -1) {
        next = cur.indexOf(value) > -1 ? [] : [value];
      } else {
        const stripped = cur.filter((v) => !exclusive || exclusive.indexOf(v) === -1);
        next =
          stripped.indexOf(value) > -1
            ? stripped.filter((v) => v !== value)
            : stripped.concat(value);
      }
      return { ...prev, [key]: next };
    });
    setError("");
  };

  const summary = (question) => {
    const a = answers[question.key];
    if (!filled(a)) return "Not answered yet";
    if (question.type === "body") {
      return a.map((k) => (REGIONS.find((r) => r.k === k) || {}).label).join(", ");
    }
    return Array.isArray(a) ? a.join(", ") : a;
  };

  const onContinue = () => {
    if (!filled(answers[q.key])) {
      setError(
        q.type === "single"
          ? "Choose one answer to carry on."
          : q.type === "body"
            ? "Tap at least one area, or choose none of these areas."
            : "Choose at least one line, including none that I know of.",
      );
      return;
    }
    setError("");
    setStep(step + 1);
  };

  const Diamond = ({ on, now }) => (
    <span
      aria-hidden="true"
      className="inline-block h-2.5 w-2.5 rotate-45 transition-colors"
      style={{
        backgroundColor: on ? brand.accentColor : "transparent",
        border: "1px solid " + (now ? brand.primaryColor : brand.accentColor),
        outline: now ? "1px solid " + brand.primaryColor : "none",
        outlineOffset: "2px",
      }}
    />
  );

  const Rule = () => (
    <div className="flex items-center justify-center gap-3 py-1" aria-hidden="true">
      <span className="h-px w-16 sm:w-24" style={{ backgroundColor: brand.accentColor }} />
      <span className="h-1.5 w-1.5 rotate-45" style={{ backgroundColor: brand.primaryColor }} />
      <span className="h-px w-16 sm:w-24" style={{ backgroundColor: brand.accentColor }} />
    </div>
  );

  const Option = ({ id, name, type, label, selected, onSelect }) => (
    <label className="dx-opt block cursor-pointer" style={{ fontVariantNumeric: "tabular-nums" }}>
      <input
        type={type}
        id={id}
        name={name}
        className="sr-only"
        checked={selected}
        onChange={onSelect}
      />
      <span
        className="flex min-h-[52px] items-center justify-between gap-4 px-4 py-3 text-[15px] leading-6 transition-colors"
        style={{
          border: "1px solid " + (selected ? brand.primaryColor : hairline),
          backgroundColor: selected ? brand.accentColor + "2e" : "transparent",
          fontWeight: selected ? 600 : 400,
        }}
      >
        <span>{label}</span>
        {selected ? (
          <Check
            className="h-4 w-4 shrink-0"
            aria-hidden="true"
            style={{ color: brand.primaryColor }}
          />
        ) : null}
      </span>
    </label>
  );

  const primaryBtn = {
    backgroundColor: brand.primaryColor,
    color: brand.accentColor,
    border: "1px solid " + brand.primaryColor,
    borderRadius: brand.radius,
  };
  const ghostBtn = {
    backgroundColor: "transparent",
    color: brand.primaryColor,
    border: "1px solid " + brand.primaryColor,
    borderRadius: brand.radius,
  };
  const btnBase =
    "dx-f min-h-[44px] px-6 py-3 text-xs font-semibold uppercase tracking-[0.18em] transition-opacity hover:opacity-85 disabled:opacity-35 disabled:hover:opacity-35";

  return (
    <div
      className="min-h-[720px] px-4 py-10 sm:px-6"
      style={{
        fontFamily: brand.fontBody,
        color: brand.primaryColor,
        backgroundColor: brand.backgroundColor,
        ["--dx-pri"]: brand.primaryColor,
      }}
    >
      <style>{`
        .dx-opt input:focus-visible + span { outline: 2px solid var(--dx-pri); outline-offset: 3px; }
        .dx-f:focus-visible { outline: 2px solid var(--dx-pri); outline-offset: 3px; }
        @keyframes dxIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
        .dx-in { animation: dxIn 240ms ease-out both; }
        @media (prefers-reduced-motion: reduce) { .dx-in { animation: none; } }
      `}</style>

      <div className="mx-auto w-full max-w-2xl">
        <header className="text-center">
          <h1
            className="text-[26px] uppercase leading-tight tracking-[0.3em] sm:text-[32px]"
            style={{ fontFamily: brand.fontHeading }}
          >
            Symptom intake
          </h1>
          <Rule />
          <p className="mx-auto max-w-xl text-[15px] leading-7" style={muted}>
            Five questions, about ten minutes. Your answers join your records and claims in your
            health story, tagged <span className="font-semibold">You told us</span>. Nothing here
            gives you a result, a score or a diagnosis. Your clinician reads it with you.
          </p>
          <p className="mt-3 text-sm" style={muted}>
            {PERSONA.name} &nbsp;·&nbsp; demo persona {PERSONA.identifier}
          </p>
        </header>

        {status !== "done" ? (
          <nav aria-label="Intake progress" className="mt-8">
            <ol className="flex items-center justify-center gap-4" aria-hidden="true">
              {QUESTIONS.map((item, i) => (
                <li key={item.key}>
                  <Diamond on={filled(answers[item.key])} now={i === step} />
                </li>
              ))}
            </ol>
            <p
              className="mt-3 text-center text-sm"
              style={{ ...muted, fontVariantNumeric: "tabular-nums" }}
            >
              {step < QUESTIONS.length
                ? "Question " + (step + 1) + " of 5 · " + q.short
                : "Review before you send"}
              {" · "}
              {answered} of 5 answered, kept on this screen
            </p>
          </nav>
        ) : null}

        {status === "done" ? (
          <section className="dx-in mt-8 p-8 text-center sm:p-10" style={frame} aria-live="polite">
            <h2
              ref={headingRef}
              tabIndex={-1}
              className="text-xl uppercase tracking-[0.22em] outline-none"
              style={{ fontFamily: brand.fontHeading }}
            >
              Sent to your health story
            </h2>
            <Rule />
            <p className="mx-auto max-w-md text-[15px] leading-7" style={muted}>
              All five answers are saved and tagged You told us, sitting on the timeline beside your
              clinic records and insurance claims. You can change any answer later.
            </p>
            <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Button
                className={btnBase}
                style={primaryBtn}
                onClick={() => navigate("health-story")}
              >
                Open my health story
              </Button>
              <Button
                className={btnBase}
                style={ghostBtn}
                onClick={() => {
                  setStatus("idle");
                  setStep(QUESTIONS.length);
                }}
              >
                Review my answers
              </Button>
            </div>
          </section>
        ) : step < QUESTIONS.length ? (
          <section key={q.key} className="dx-in mt-6 p-6 sm:p-8" style={frame}>
            <h2
              id={"q-" + q.key}
              ref={headingRef}
              tabIndex={-1}
              className="text-balance text-center text-[21px] leading-8 outline-none sm:text-[24px]"
              style={{ fontFamily: brand.fontHeading }}
            >
              {q.title}
            </h2>
            {q.helper ? (
              <p className="mt-2 text-center text-sm" style={muted}>
                {q.helper}
              </p>
            ) : null}

            <div className="mt-6">
              {error ? (
                <p
                  role="alert"
                  className="mb-4 flex items-center gap-2 px-3 py-2 text-sm font-medium"
                  style={{ border: "1px solid " + brand.primaryColor }}
                >
                  <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
                  {error}
                </p>
              ) : null}

              {q.type === "single" ? (
                <div
                  role="radiogroup"
                  aria-labelledby={"q-" + q.key}
                  aria-describedby={"why-" + q.key}
                  className="space-y-2"
                >
                  {q.options.map((opt, i) => (
                    <Option
                      key={opt}
                      id={q.key + "-" + i}
                      name={q.key}
                      type="radio"
                      label={opt}
                      selected={answers[q.key] === opt}
                      onSelect={() => setSingle(q.key, opt)}
                    />
                  ))}
                </div>
              ) : null}

              {q.type === "multi" ? (
                <div
                  role="group"
                  aria-labelledby={"q-" + q.key}
                  aria-describedby={"why-" + q.key}
                  className="space-y-2"
                >
                  {q.options.map((opt, i) => (
                    <Option
                      key={opt}
                      id={q.key + "-" + i}
                      name={q.key + "-" + i}
                      type="checkbox"
                      label={opt}
                      selected={(answers[q.key] || []).indexOf(opt) > -1}
                      onSelect={() => toggleMulti(q.key, opt, q.exclusive)}
                    />
                  ))}
                </div>
              ) : null}

              {q.type === "body" ? (
                <div role="group" aria-labelledby={"q-" + q.key} aria-describedby={"why-" + q.key}>
                  <div className="relative mx-auto grid max-w-md grid-cols-3 gap-2">
                    <span
                      aria-hidden="true"
                      className="pointer-events-none absolute bottom-2 left-1/2 top-2 w-px"
                      style={{ backgroundColor: brand.accentColor }}
                    />
                    {REGIONS.map((r) => {
                      const on = (answers.body_map || []).indexOf(r.k) > -1;
                      return (
                        <button
                          key={r.k}
                          type="button"
                          aria-pressed={on}
                          onClick={() => toggleMulti("body_map", r.k, null)}
                          className={
                            "dx-f relative z-10 min-h-[52px] px-2 py-2 text-[13px] leading-tight transition-colors " +
                            COL[r.col]
                          }
                          style={{
                            border: "1px solid " + (on ? brand.primaryColor : hairline),
                            backgroundColor: on ? brand.accentColor + "2e" : brand.backgroundColor,
                            fontWeight: on ? 600 : 400,
                          }}
                        >
                          {on ? (
                            <Check
                              className="mx-auto mb-1 h-3.5 w-3.5"
                              aria-hidden="true"
                              style={{ color: brand.primaryColor }}
                            />
                          ) : null}
                          {r.label}
                        </button>
                      );
                    })}
                  </div>
                  <div className="mx-auto mt-2 max-w-md">
                    <Option
                      id="body-none"
                      name="body-none"
                      type="checkbox"
                      label="None of these areas fit"
                      selected={(answers.body_map || []).indexOf("none") > -1}
                      onSelect={() =>
                        setAnswers((prev) => {
                          const cur = prev.body_map || [];
                          setError("");
                          return { ...prev, body_map: cur.indexOf("none") > -1 ? [] : ["none"] };
                        })
                      }
                    />
                  </div>
                </div>
              ) : null}
            </div>

            <aside
              id={"why-" + q.key}
              className="mt-6 px-4 py-4"
              style={{
                borderTop: "1px solid " + brand.accentColor,
                borderBottom: "1px solid " + brand.accentColor,
              }}
            >
              <p className="text-[11px] font-semibold uppercase tracking-[0.22em]">Why we ask</p>
              <p className="mt-2 text-sm leading-6" style={muted}>
                {q.why}
              </p>
            </aside>

            <div className="mt-8 flex items-center justify-between gap-3">
              <Button
                className={btnBase}
                style={ghostBtn}
                disabled={step === 0}
                onClick={() => {
                  setError("");
                  setStep(Math.max(0, step - 1));
                }}
              >
                <ArrowLeft className="mr-2 inline h-4 w-4" aria-hidden="true" />
                Back
              </Button>
              <Button className={btnBase} style={primaryBtn} onClick={onContinue}>
                {step === QUESTIONS.length - 1 ? "Review answers" : "Continue"}
              </Button>
            </div>
          </section>
        ) : (
          <section className="dx-in mt-6 p-6 sm:p-8" style={frame}>
            <h2
              ref={headingRef}
              tabIndex={-1}
              className="text-center text-[21px] uppercase tracking-[0.22em] outline-none"
              style={{ fontFamily: brand.fontHeading }}
            >
              Your answers
            </h2>
            <Rule />

            {status === "error" ? (
              <div
                role="alert"
                className="dx-in mb-6 px-4 py-4"
                style={{ border: "1px solid " + brand.primaryColor }}
              >
                <p className="flex items-center gap-2 text-sm font-semibold">
                  <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
                  Your answers did not reach your health story
                </p>
                <p className="mt-2 text-sm leading-6" style={muted}>
                  The connection dropped while sending. Nothing is lost: all five answers are still
                  on this screen exactly as you left them. Send them again.
                </p>
              </div>
            ) : null}

            <ol className="space-y-0">
              {QUESTIONS.map((item, i) => (
                <li
                  key={item.key}
                  className="flex flex-col gap-2 py-4 sm:flex-row sm:items-start sm:justify-between sm:gap-6"
                  style={{ borderTop: i === 0 ? "none" : "1px solid " + hairline }}
                >
                  <div className="min-w-0">
                    <p className="text-[11px] font-semibold uppercase tracking-[0.2em]">
                      {item.short}
                    </p>
                    <p
                      className="mt-1 text-[15px] leading-6"
                      style={{ fontVariantNumeric: "tabular-nums" }}
                    >
                      {summary(item)}
                    </p>
                    <Badge
                      className="mt-2 inline-block px-2 py-0.5 text-[11px] uppercase tracking-[0.14em]"
                      style={{
                        backgroundColor: brand.accentColor + "33",
                        color: brand.primaryColor,
                        border: "1px solid " + brand.accentColor,
                        borderRadius: brand.radius,
                      }}
                    >
                      You told us
                    </Badge>
                  </div>
                  <Button
                    className="dx-f min-h-[44px] shrink-0 px-4 py-2 text-xs font-semibold uppercase tracking-[0.16em] transition-opacity hover:opacity-70"
                    style={ghostBtn}
                    onClick={() => {
                      setStatus("idle");
                      setStep(i);
                    }}
                  >
                    <Edit className="mr-2 inline h-3.5 w-3.5" aria-hidden="true" />
                    Change
                  </Button>
                </li>
              ))}
            </ol>

            <p className="mt-6 text-center text-sm leading-6" style={muted}>
              Sending adds these five answers to your timeline. It does not produce a result for you
              to read, and it does not contact anyone on its own.
            </p>

            <div className="mt-8 flex items-center justify-between gap-3">
              <Button
                className={btnBase}
                style={ghostBtn}
                disabled={status === "saving"}
                onClick={() => {
                  setStatus("idle");
                  setStep(QUESTIONS.length - 1);
                }}
              >
                <ArrowLeft className="mr-2 inline h-4 w-4" aria-hidden="true" />
                Back
              </Button>
              <Button
                className={btnBase}
                style={primaryBtn}
                aria-busy={status === "saving"}
                disabled={status === "saving"}
                onClick={() => setStatus("saving")}
              >
                {status === "saving"
                  ? "Sending"
                  : status === "error"
                    ? "Try sending again"
                    : "Send to my health story"}
              </Button>
            </div>
          </section>
        )}

        <p className="mt-8 text-center text-sm" style={muted}>
          Taking a break? Your answers stay here while this page is open.{" "}
          <button
            type="button"
            className="dx-f font-semibold underline underline-offset-4 hover:opacity-70"
            onClick={() => navigate("health-story")}
          >
            Go to my health story
          </button>
        </p>
      </div>
    </div>
  );
}
