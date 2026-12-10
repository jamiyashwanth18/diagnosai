// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";
import { useLocation } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataList } from "@/blocks";
import { api } from "@/api/client";

const { Button, Input, Label, Switch, Tabs, Stat, Empty } = UI;

const { Check, Clock, Filter, ArrowLeft, AlertCircle } = Icons;

// My health story — patient side of DiagnosAI (invite link, persona pick, merged timeline, visit prep, share).
// No risk score, risk tier or named likely disease appears anywhere in this screen (US-010).

const HEAD = { fontFamily: brand.fontHeading, letterSpacing: "0.16em", color: brand.primaryColor };
const TAGS = { record: "Record", claim: "Insurance claim", told: "You told us" };
const TABS = [
  { key: "story", label: "Health story" },
  { key: "prep", label: "Visit prep" },
  { key: "share", label: "Share" },
];
const FILTERS = [
  { key: "all", label: "Everything" },
  { key: "record", label: "Records" },
  { key: "claim", label: "Insurance claims" },
  { key: "told", label: "You told us" },
];

const SOURCE_KEY = { Record: "record", "Insurance claim": "claim", "You told us": "told" };

function formatTimelineDate(iso) {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

// Normalizes the API's merged timeline (AC-018) into the shape the demo mock personas
// already use, newest first, with each item's source key for the shared Tag (AC-019)
// and each gap (AC-020) shown as a dated line rather than silently skipped.
function normalizeTimeline(data) {
  const items = (data.timeline || []).map((item) => ({
    sortDate: item.date,
    d: formatTimelineDate(item.date),
    src: SOURCE_KEY[item.source] || "record",
    t: item.summary,
    by: "",
    note: item.answer || null,
  }));
  const gaps = (data.gaps || []).map((g) => ({
    sortDate: g.start,
    gap: `Nothing reachable between ${formatTimelineDate(g.start)} and ${formatTimelineDate(g.end)}.`,
  }));
  return [...items, ...gaps].sort(
    (a, b) => new Date(b.sortDate).getTime() - new Date(a.sortDate).getTime(),
  );
}

const PERSONAS = [
  {
    id: "hero-01",
    name: "Marcus Ellery",
    sub: "Age 34, Portland, Oregon",
    meta: "3 practices, 2 insurers",
    badge: "Check-in complete",
    synced:
      "Cascade Health Plan claims last refreshed 8 Dec 2026. New claims can take up to 30 days to reach us.",
    span: "May 2019 to today",
    story:
      "Since May 2019 you have been seen six times about back pain, across three practices and two insurers. Those visits sit in four separate systems, so no clinician has ever read them in one run. Here they are in one order, newest first.",
    patterns: [
      "Stiffness in the morning lasting about 50 minutes, most days, for roughly three years.",
      "Pain that wakes you after 3am and settles once you are up and moving.",
      "Naproxen helped within two days, both times it was tried.",
    ],
    questions: [
      "Does the pattern of my morning stiffness and night pain fit inflammatory back pain?",
      "My October 2025 MRI report mentions changes at both sacroiliac joints. Is that worth another look?",
      "Would blood work or a referral be a reasonable next step for me?",
    ],
    ruledOut: null,
    timeline: [
      {
        d: "18 Nov 2026",
        src: "told",
        t: "Symptom check-in answers",
        by: "Your own words",
        note: "Morning stiffness most days, about 50 minutes. Pain wakes you after 3am and eases once you move.",
      },
      {
        d: "02 Oct 2026",
        src: "record",
        t: "Primary care visit",
        by: "Dr. Elaine Vossberg, Alder Street Family Medicine",
        note: "Fourth visit for the same low back pain. Naproxen noted as helping within two days.",
      },
      {
        d: "21 Jun 2026",
        src: "claim",
        t: "Physical therapy, 6 visits",
        by: "Willamette Spine and Sport, billed to Cascade Health Plan",
        note: "$742 billed, $120 paid by you.",
      },
      { gap: "Nothing reachable between October 2025 and June 2026, 8 months" },
      {
        d: "09 Oct 2025",
        src: "record",
        t: "Lumbar spine MRI report",
        by: "Rose City Imaging",
        note: "Report text notes changes at both sacroiliac joints.",
      },
      {
        d: "30 Mar 2025",
        src: "claim",
        t: "Urgent care visit",
        by: "Burnside Urgent Care, billed to Cascade Health Plan",
        note: "Coded as a lumbar strain.",
      },
      { gap: "Nothing reachable for 2024, you changed insurer that January" },
      {
        d: "02 May 2019",
        src: "record",
        t: "First recorded back pain visit",
        by: "Alder Street Family Medicine",
        note: "Age 27. Advised rest and ibuprofen.",
      },
    ],
  },
  {
    id: "hero-04",
    name: "Tomás Berendt",
    sub: "Age 37, Tacoma, Washington",
    meta: "4 practices, 1 insurer",
    badge: "Check-in complete",
    synced: "Evergreen Mutual claims last refreshed 7 Dec 2026.",
    span: "Feb 2023 to today",
    story:
      "Your eye visits and your back visits have never sat in the same place. One clinic treated your eyes, two others looked at your back, and the insurer held the rest. Read together, they make a single run of events.",
    patterns: [
      "Two episodes of iritis in the same eye, fourteen months apart.",
      "Buttock pain that switches sides, worst after sitting through a long shift.",
    ],
    questions: [
      "My eye inflammation and my back pain have been treated separately. Could they be related?",
      "Is pain that moves from one side to the other worth describing to a specialist?",
      "What would you want to know about my family's health history?",
    ],
    ruledOut: null,
    timeline: [
      {
        d: "05 Dec 2026",
        src: "told",
        t: "Symptom check-in answers",
        by: "Your own words",
        note: "Buttock pain that switches sides. Stiffness worst after a long shift seated.",
      },
      {
        d: "14 Nov 2026",
        src: "record",
        t: "Eye clinic visit",
        by: "Dr. Hanna Lindqvist, Puget Eye Associates",
        note: "Second episode of iritis, right eye. Steroid drops prescribed.",
      },
      {
        d: "27 Aug 2026",
        src: "claim",
        t: "Emergency department visit",
        by: "Harborview billing, Evergreen Mutual",
        note: "Coded as acute eye pain, $1,180 billed.",
      },
      { gap: "Nothing reachable between December 2024 and August 2026, 20 months" },
      {
        d: "03 Dec 2024",
        src: "record",
        t: "Walk-in clinic visit",
        by: "Rainier Family Health",
        note: "Lower back pain for five months. Advised stretching.",
      },
      {
        d: "19 Feb 2023",
        src: "claim",
        t: "Chiropractic care, 10 visits",
        by: "Ballard Spine Care, Evergreen Mutual",
        note: "$640 billed.",
      },
    ],
  },
  {
    id: "hero-05",
    name: "Renée Okafor",
    sub: "Age 45, Dearborn, Michigan",
    meta: "2 practices, 1 insurer",
    badge: "Check-in not started",
    synced: "Midwest Guild Plan claims last refreshed 6 Dec 2026.",
    span: "Jan 2019 to today",
    story: null,
    patterns: [],
    questions: [],
    ruledOut: null,
    timeline: [
      {
        d: "22 Sep 2026",
        src: "claim",
        t: "Annual physical",
        by: "Lakeshore Primary Care, billed to Midwest Guild Plan",
        note: "$210 billed, no notes released to us.",
      },
      { gap: "Nothing reachable between June 2021 and September 2026, five years we cannot pull" },
      {
        d: "11 Jun 2021",
        src: "record",
        t: "Occupational health screening",
        by: "Dearborn Works Clinic",
        note: "Back pain mentioned in passing, no follow-up recorded.",
      },
      {
        d: "08 Jan 2019",
        src: "claim",
        t: "Pharmacy claim, naproxen 500mg",
        by: "Midwest Guild Plan",
        note: "Thirty tablets, one fill, not repeated.",
      },
    ],
  },
  {
    id: "hero-07",
    name: "Jonah Breslin",
    sub: "Age 38, Camden, New Jersey",
    meta: "3 practices, 1 insurer",
    badge: "Workup update ready",
    synced: "Liberty Shore Plan claims last refreshed 9 Dec 2026.",
    span: "Aug 2026 to today",
    story:
      "Your records from the last five months are now in one place: the visit that started things off, the tests that followed, and what your rheumatologist found when she went through them with you.",
    patterns: [
      "Morning stiffness of about 20 minutes, worse after a long drive.",
      "Pain steady through the day rather than easing with movement.",
    ],
    questions: [
      "Now that the inflammation tests are back, what should we look at next?",
      "Should I keep a record of the stiffness, and for how long?",
    ],
    ruledOut:
      "On 21 November your rheumatologist went through your blood tests and your sacroiliac joint MRI with you. The inflammation she was checking for was not there. That question is settled. Your back pain itself stays on the list to work through with your primary care clinician, and nothing here needs an urgent step.",
    timeline: [
      {
        d: "21 Nov 2026",
        src: "record",
        t: "Rheumatology follow-up",
        by: "Dr. Priya Nandakumar, Camden Rheumatology",
        note: "Blood work and MRI reviewed together. No inflammatory changes seen.",
      },
      {
        d: "02 Nov 2026",
        src: "record",
        t: "Sacroiliac joint MRI report",
        by: "Camden Imaging",
        note: "Report describes no bone marrow oedema at either joint.",
      },
      {
        d: "18 Oct 2026",
        src: "claim",
        t: "Blood panel, CRP and ESR",
        by: "Riverfront Labs, billed to Liberty Shore Plan",
        note: "$86 billed, $0 paid by you.",
      },
      {
        d: "29 Sep 2026",
        src: "told",
        t: "Symptom check-in answers",
        by: "Your own words",
        note: "Stiffness in the morning, around 20 minutes, worse after a long drive.",
      },
      {
        d: "12 Aug 2026",
        src: "record",
        t: "Primary care visit",
        by: "Haddon Avenue Medical",
        note: "Back pain for seven months. Referral to rheumatology made.",
      },
    ],
  },
];

const QR = (() => {
  const g = 13,
    rows = [];
  let s = 20261210;
  const finder = (x, y) => (x < 4 && y < 4) || (x > 8 && y < 4) || (x < 4 && y > 8);
  for (let y = 0; y < g; y++) {
    const row = [];
    for (let x = 0; x < g; x++) {
      if (finder(x, y)) {
        const lx = x > 8 ? x - 9 : x,
          ly = y > 8 ? y - 9 : y;
        row.push(
          lx === 0 || lx === 3 || ly === 0 || ly === 3 || (lx > 0 && lx < 3 && ly > 0 && ly < 3)
            ? 1
            : 0,
        );
      } else {
        s = (s * 48271) % 2147483647;
        row.push(s % 100 < 46 ? 1 : 0);
      }
    }
    rows.push(row);
  }
  return rows;
})();

const Rule = ({ className = "" }) => (
  <div className={"flex items-center gap-3 " + className} aria-hidden="true">
    <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
    <span className="h-1.5 w-1.5 rotate-45" style={{ backgroundColor: brand.accentColor }} />
    <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
  </div>
);

const Frame = ({ children, className = "" }) => (
  <div className={"p-[3px] border " + className} style={{ borderColor: brand.primaryColor }}>
    <div className="border h-full" style={{ borderColor: brand.accentColor }}>
      {children}
    </div>
  </div>
);

const Tag = ({ src }) => {
  const st =
    src === "told"
      ? {
          backgroundColor: brand.accentColor,
          borderColor: brand.accentColor,
          color: brand.primaryColor,
        }
      : src === "claim"
        ? { borderColor: brand.neutralColor, color: brand.primaryColor, borderStyle: "dashed" }
        : { borderColor: brand.primaryColor, color: brand.primaryColor };
  return (
    <span
      className="inline-flex items-center border px-2 py-0.5 text-xs uppercase tracking-[0.12em] whitespace-nowrap"
      style={st}
    >
      {TAGS[src]}
    </span>
  );
};

export default function Screen() {
  const navigate = useNavigate();
  const location = useLocation();
  // AC-008: a persona picked on the invite link's persona-select screen arrives here
  // through the navigation, already chosen, so this screen never offers any other persona.
  const selected = location.state || null;
  const [linkValid, setLinkValid] = React.useState(true);
  const [personaId, setPersonaId] = React.useState(selected?.personaId ?? null);
  const [loading, setLoading] = React.useState(Boolean(selected?.personaId));
  const [tab, setTab] = React.useState("story");
  const [filter, setFilter] = React.useState("all");
  const [share, setShare] = React.useState("idle");
  const [copied, setCopied] = React.useState(false);
  const [apiItems, setApiItems] = React.useState([]);
  const [timelineError, setTimelineError] = React.useState(false);
  const [visitPrep, setVisitPrep] = React.useState(null);
  const [visitPrepError, setVisitPrepError] = React.useState(false);

  React.useEffect(() => {
    if (!loading) return;
    if (!PERSONAS.some((p) => p.id === personaId)) return;
    const t = setTimeout(() => setLoading(false), 750);
    return () => clearTimeout(t);
  }, [loading, personaId]);

  // AC-018/AC-019/AC-020: fetch the merged timeline for a persona the demo mock data
  // does not know (a real one picked through the invite link), tagging and ordering it
  // the way the mock personas already are.
  React.useEffect(() => {
    if (!personaId || PERSONAS.some((p) => p.id === personaId)) return undefined;
    let cancelled = false;
    setLoading(true);
    setTimelineError(false);
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/timeline", {
        params: { path: { patient_id: personaId } },
      });
      if (cancelled) return;
      if (error || !data) {
        setTimelineError(true);
        setApiItems([]);
      } else {
        setApiItems(normalizeTimeline(data));
      }
      setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [personaId]);

  // AC-028/AC-029: fetch the plain-language visit-prep sheet for a persona the demo mock
  // data does not know (a real one, picked through the invite link). Contains no risk
  // score, risk tier or named disease, by contract of the endpoint.
  React.useEffect(() => {
    if (!personaId || PERSONAS.some((p) => p.id === personaId)) return undefined;
    let cancelled = false;
    setVisitPrepError(false);
    setVisitPrep(null);
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/visit-prep", {
        params: { path: { patient_id: personaId } },
      });
      if (cancelled) return;
      if (error || !data) {
        setVisitPrepError(true);
      } else {
        setVisitPrep(data);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [personaId]);

  React.useEffect(() => {
    if (share !== "creating") return;
    const t = setTimeout(() => setShare("ready"), 650);
    return () => clearTimeout(t);
  }, [share]);

  React.useEffect(() => {
    if (!copied) return;
    const t = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(t);
  }, [copied]);

  const mockPersona = PERSONAS.find((p) => p.id === personaId) || null;
  // NFR-008: a persona the demo mock data does not know about (a real one, picked through
  // the invite link) still shows, built from only what was selected -- never another
  // persona's data.
  const persona =
    mockPersona ||
    (personaId && selected?.personaId === personaId
      ? {
          id: selected.personaId,
          name: selected.label || "Your health story",
          sub: "",
          meta: "",
          badge: "",
          synced: "",
          span: "",
          story: null,
          patterns: [],
          questions: [],
          ruledOut: null,
          timeline: [],
        }
      : null);
  const pick = (item) => {
    setPersonaId(item.id);
    setLoading(true);
    setTab("story");
    setFilter("all");
    setShare("idle");
  };

  const primaryBtn = {
    backgroundColor: brand.primaryColor,
    color: brand.accentColor,
    borderRadius: 0,
    letterSpacing: "0.1em",
  };
  const ghostBtn = {
    backgroundColor: "transparent",
    color: brand.primaryColor,
    border: "1px solid " + brand.primaryColor,
    borderRadius: 0,
  };
  const hair = brand.neutralColor;
  const muted = { color: brand.primaryColor, opacity: 0.78 };

  const entries = persona ? (mockPersona ? persona.timeline : apiItems) : [];
  const visible = entries.filter((e) =>
    e.gap ? filter === "all" : filter === "all" || e.src === filter,
  );
  const realCount = entries.filter((e) => !e.gap).length;
  const gapCount = entries.filter((e) => e.gap).length;

  return (
    <div
      className="mx-auto max-w-5xl px-4 py-8 md:py-12"
      style={{
        fontFamily: brand.fontBody,
        color: brand.primaryColor,
        fontVariantNumeric: "tabular-nums",
      }}
    >
      <style>{`@keyframes dSlide{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}.d-in{animation:dSlide .34s ease-out both}@media (prefers-reduced-motion: reduce){.d-in{animation:none}}`}</style>

      <header className="text-center">
        <h1 className="uppercase text-3xl md:text-4xl" style={HEAD}>
          My health story
        </h1>
        <Rule className="mx-auto mt-5 max-w-sm" />
        <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed" style={muted}>
          Your visits, claims and your own answers, merged into one order, with the source of every
          line shown.
        </p>
      </header>

      {!linkValid && (
        <Frame className="mx-auto mt-10 max-w-xl d-in">
          <div className="p-8 text-center">
            <AlertCircle
              className="mx-auto h-6 w-6"
              aria-hidden="true"
              style={{ color: brand.primaryColor }}
            />
            <h2 className="mt-4 uppercase text-lg" style={HEAD}>
              This invite link is not valid
            </h2>
            <p className="mx-auto mt-3 max-w-sm text-base leading-relaxed" style={muted}>
              The link has expired or was retyped with a character missing. Ask whoever sent it to
              issue a fresh invite, then open that one. Nothing of yours was shown.
            </p>
            <Button
              className="mt-6 min-h-[44px] px-6 uppercase text-sm"
              style={primaryBtn}
              onClick={() => setLinkValid(true)}
            >
              Open the working demo invite
            </Button>
          </div>
        </Frame>
      )}

      {linkValid && !persona && (
        <section className="mt-10" aria-labelledby="pick-h">
          <Frame>
            <div className="p-6 md:p-8">
              <h2 id="pick-h" className="uppercase text-xl text-center" style={HEAD}>
                Choose a demo persona
              </h2>
              <p
                className="mx-auto mt-3 max-w-lg text-center text-base leading-relaxed"
                style={muted}
              >
                This invite opens the demo patient app. Every person below is synthetic. Once you
                pick one, you see only that person's data.
              </p>
              <Rule className="mx-auto my-6 max-w-xs" />
              <DataList
                items={PERSONAS.map((p) => ({
                  id: p.id,
                  title: p.name,
                  subtitle: p.sub,
                  meta: p.meta,
                  badge: p.badge,
                }))}
                searchable
                onItemClick={pick}
                emptyText="No persona matches that name. Clear the search to see all four."
              />
            </div>
          </Frame>
          <p className="mt-6 text-center text-sm" style={muted}>
            <button
              type="button"
              className="underline underline-offset-4 min-h-[44px] px-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
              style={{ outlineColor: brand.primaryColor, color: brand.primaryColor }}
              onClick={() => setLinkValid(false)}
            >
              Show what an expired invite link looks like
            </button>
          </p>
        </section>
      )}

      {linkValid && persona && (
        <div className="mt-10">
          <div
            className="flex flex-wrap items-baseline justify-between gap-3 border-b pb-4"
            style={{ borderColor: hair }}
          >
            <div>
              <h2 className="uppercase text-xl" style={HEAD}>
                {persona.name}
              </h2>
              <p className="mt-1 text-sm" style={muted}>
                Synthetic demo data, {persona.id}. {persona.span}.
              </p>
            </div>
            <Button
              className="min-h-[44px] px-4 text-sm uppercase"
              style={ghostBtn}
              onClick={() => setPersonaId(null)}
            >
              <ArrowLeft className="mr-2 h-4 w-4" aria-hidden="true" /> Switch persona
            </Button>
          </div>

          <div className="mt-6">
            <Tabs tabs={TABS} active={tab} onChange={setTab} />
          </div>

          {loading && (
            <div className="mt-8" aria-busy="true">
              <p className="text-sm" style={muted}>
                Merging records and claims for {persona.name}.
              </p>
              <ul className="mt-5 space-y-5">
                {[0, 1, 2, 3].map((i) => (
                  <li
                    key={i}
                    className="grid grid-cols-[84px_1fr] gap-4 border-t pt-5"
                    style={{ borderColor: hair }}
                  >
                    <div
                      className="h-3 animate-pulse"
                      style={{ backgroundColor: brand.neutralColor, opacity: 0.35 }}
                    />
                    <div className="space-y-2">
                      <div
                        className="h-3 w-2/5 animate-pulse"
                        style={{ backgroundColor: brand.neutralColor, opacity: 0.35 }}
                      />
                      <div
                        className="h-3 w-4/5 animate-pulse"
                        style={{ backgroundColor: brand.neutralColor, opacity: 0.22 }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {!loading && tab === "story" && timelineError && (
            <section className="mt-8" aria-label="Merged timeline">
              <p className="text-sm" style={muted}>
                Your timeline did not load. Try again in a moment.
              </p>
            </section>
          )}

          {!loading && tab === "story" && !timelineError && (
            <section className="mt-8" aria-label="Merged timeline">
              <Frame>
                <div className="grid grid-cols-1 sm:grid-cols-3">
                  <Stat
                    label="Items in your story"
                    value={String(realCount)}
                    hint="Records, claims and your answers"
                    className="p-5"
                  />
                  <Stat
                    label="Stretches we cannot reach"
                    value={String(gapCount)}
                    hint="Marked in the list below"
                    className="p-5 sm:border-l"
                  />
                  <Stat
                    label="Sources"
                    value={persona.meta}
                    hint="Pulled for this persona"
                    className="p-5 sm:border-l"
                  />
                </div>
              </Frame>

              <p className="mt-5 text-sm" style={muted}>
                {persona.synced}
              </p>

              <div
                className="mt-6 flex flex-wrap gap-2"
                role="group"
                aria-label="Filter the story by source"
              >
                {FILTERS.map((f) => {
                  const on = filter === f.key;
                  return (
                    <button
                      key={f.key}
                      type="button"
                      aria-pressed={on}
                      onClick={() => setFilter(f.key)}
                      className="min-h-[44px] border px-4 text-xs uppercase tracking-[0.12em] transition-colors duration-150 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
                      style={{
                        outlineColor: brand.primaryColor,
                        backgroundColor: on ? brand.primaryColor : "transparent",
                        color: on ? brand.accentColor : brand.primaryColor,
                        borderColor: on ? brand.primaryColor : hair,
                      }}
                    >
                      {on && <Check className="mr-2 inline h-3.5 w-3.5" aria-hidden="true" />}
                      {f.label}
                    </button>
                  );
                })}
              </div>

              {visible.filter((e) => !e.gap).length === 0 ? (
                <div className="mt-8">
                  <Empty
                    title="Nothing from that source yet"
                    description={`${persona.name} has not answered the symptom check-in, so there is nothing here in her own words. Everything else in her story is still under "Everything".`}
                    action={
                      <Button
                        className="min-h-[44px] px-5 text-sm uppercase"
                        style={primaryBtn}
                        onClick={() => navigate("intake")}
                      >
                        Start the symptom check-in
                      </Button>
                    }
                  />
                </div>
              ) : (
                <ol className="mt-6">
                  {visible.map((e, i) =>
                    e.gap ? (
                      <li
                        key={"g" + i}
                        className="d-in border-t py-5"
                        style={{ borderColor: hair, animationDelay: i * 40 + "ms" }}
                      >
                        <div className="flex items-center gap-3">
                          <span
                            className="flex-1 border-t border-dashed"
                            style={{ borderColor: brand.neutralColor }}
                          />
                          <span className="text-xs uppercase tracking-[0.14em]" style={muted}>
                            Gap in your story
                          </span>
                          <span
                            className="flex-1 border-t border-dashed"
                            style={{ borderColor: brand.neutralColor }}
                          />
                        </div>
                        <p className="mt-2 text-center text-sm" style={muted}>
                          {e.gap}
                        </p>
                      </li>
                    ) : (
                      <li
                        key={e.d + e.t}
                        className="d-in grid grid-cols-1 gap-2 border-t py-5 sm:grid-cols-[108px_1fr] sm:gap-5"
                        style={{ borderColor: hair, animationDelay: i * 40 + "ms" }}
                      >
                        <p className="text-sm" style={muted}>
                          {e.d}
                        </p>
                        <div>
                          <div className="flex flex-wrap items-center gap-3">
                            <h3 className="text-base font-semibold">{e.t}</h3>
                            <Tag src={e.src} />
                          </div>
                          {e.by && (
                            <p className="mt-1 text-sm" style={muted}>
                              {e.by}
                            </p>
                          )}
                          {e.note && (
                            <p className="mt-2 max-w-2xl text-base leading-relaxed">{e.note}</p>
                          )}
                        </div>
                      </li>
                    ),
                  )}
                </ol>
              )}
            </section>
          )}

          {!loading && tab === "prep" && (
            <section className="mt-8" aria-label="Visit prep sheet">
              {mockPersona ? (
                !persona.story ? (
                  <Empty
                    title="Your visit-prep sheet starts with a check-in"
                    description="It takes about ten minutes, one question per screen. Your answers join your story tagged 'You told us', and the sheet is written from there."
                    action={
                      <Button
                        className="min-h-[44px] px-5 text-sm uppercase"
                        style={primaryBtn}
                        onClick={() => navigate("intake")}
                      >
                        Start the symptom check-in
                      </Button>
                    }
                  />
                ) : (
                  <div className="space-y-8">
                    {persona.ruledOut && (
                      <Frame className="d-in">
                        <div className="p-6 md:p-8" style={{ backgroundColor: brand.accentColor }}>
                          <h3 className="uppercase text-base" style={HEAD}>
                            What your workup settled
                          </h3>
                          <p
                            className="mt-3 max-w-2xl text-base leading-relaxed"
                            style={{ color: brand.primaryColor }}
                          >
                            {persona.ruledOut}
                          </p>
                        </div>
                      </Frame>
                    )}

                    <div>
                      <h3 className="uppercase text-base" style={HEAD}>
                        In plain language
                      </h3>
                      <p className="mt-3 max-w-2xl text-base leading-relaxed">{persona.story}</p>
                    </div>

                    <Rule className="max-w-md" />

                    <div className="grid gap-8 md:grid-cols-2">
                      <div>
                        <h3 className="uppercase text-base" style={HEAD}>
                          Patterns worth raising
                        </h3>
                        <ul className="mt-4 space-y-4">
                          {persona.patterns.map((p) => (
                            <li
                              key={p}
                              className="border-l-2 pl-4 text-base leading-relaxed"
                              style={{ borderColor: brand.accentColor }}
                            >
                              {p}
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <h3 className="uppercase text-base" style={HEAD}>
                          Questions to ask
                        </h3>
                        <ul className="mt-4 space-y-4">
                          {persona.questions.map((q) => (
                            <li
                              key={q}
                              className="border-l-2 pl-4 text-base leading-relaxed"
                              style={{ borderColor: brand.accentColor }}
                            >
                              {q}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>

                    <p
                      className="max-w-2xl border-t pt-5 text-sm leading-relaxed"
                      style={{ ...muted, borderColor: hair }}
                    >
                      This sheet describes what is already in your records and what you told us. It
                      gives no result and names no condition. Your clinician decides what it means.
                    </p>
                  </div>
                )
              ) : visitPrepError ? (
                <p className="text-sm" style={muted}>
                  Your visit-prep sheet did not load. Try again in a moment.
                </p>
              ) : !visitPrep ? (
                <p className="text-sm" style={muted} aria-busy="true">
                  Preparing your visit-prep sheet.
                </p>
              ) : visitPrep.timeline.length === 0 &&
                visitPrep.patterns.length === 0 &&
                visitPrep.questions.length === 0 ? (
                <Empty
                  title="Your visit-prep sheet starts with a check-in"
                  description="It takes about ten minutes, one question per screen. Your answers join your story tagged 'You told us', and the sheet is written from there."
                  action={
                    <Button
                      className="min-h-[44px] px-5 text-sm uppercase"
                      style={primaryBtn}
                      onClick={() => navigate("intake")}
                    >
                      Start the symptom check-in
                    </Button>
                  }
                />
              ) : (
                <div className="space-y-8">
                  {visitPrep.postWorkupUpdate && (
                    <Frame className="d-in">
                      <div className="p-6 md:p-8" style={{ backgroundColor: brand.accentColor }}>
                        <h3 className="uppercase text-base" style={HEAD}>
                          What your workup settled
                        </h3>
                        <p
                          className="mt-3 max-w-2xl text-base leading-relaxed"
                          style={{ color: brand.primaryColor }}
                        >
                          {visitPrep.postWorkupUpdate}
                        </p>
                      </div>
                    </Frame>
                  )}

                  <div>
                    <h3 className="uppercase text-base" style={HEAD}>
                      In plain language
                    </h3>
                    <ul className="mt-3 space-y-3">
                      {visitPrep.timeline.map((item) => (
                        <li
                          key={item.date + item.description}
                          className="max-w-2xl text-base leading-relaxed"
                        >
                          <span style={muted}>{formatTimelineDate(item.date)}: </span>
                          {item.description}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <Rule className="max-w-md" />

                  <div className="grid gap-8 md:grid-cols-2">
                    <div>
                      <h3 className="uppercase text-base" style={HEAD}>
                        Patterns worth raising
                      </h3>
                      <ul className="mt-4 space-y-4">
                        {visitPrep.patterns.map((p) => (
                          <li
                            key={p}
                            className="border-l-2 pl-4 text-base leading-relaxed"
                            style={{ borderColor: brand.accentColor }}
                          >
                            {p}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h3 className="uppercase text-base" style={HEAD}>
                        Questions to ask
                      </h3>
                      <ul className="mt-4 space-y-4">
                        {visitPrep.questions.map((q) => (
                          <li
                            key={q}
                            className="border-l-2 pl-4 text-base leading-relaxed"
                            style={{ borderColor: brand.accentColor }}
                          >
                            {q}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <p
                    className="max-w-2xl border-t pt-5 text-sm leading-relaxed"
                    style={{ ...muted, borderColor: hair }}
                  >
                    This sheet describes what is already in your records and what you told us. It
                    gives no result and names no condition. Your clinician decides what it means.
                  </p>
                </div>
              )}
            </section>
          )}

          {!loading && tab === "share" && (
            <section className="mt-8 max-w-2xl" aria-label="Share with a clinician">
              <h3 className="uppercase text-base" style={HEAD}>
                Share with a clinician
              </h3>
              <p className="mt-3 text-base leading-relaxed" style={muted}>
                A clinician who opens this link reads your story and your visit-prep sheet. They
                sign in first, so no one else can open it.
              </p>

              {share === "idle" && (
                <Button
                  className="mt-6 min-h-[44px] px-6 text-sm uppercase"
                  style={primaryBtn}
                  onClick={() => setShare("creating")}
                >
                  Create a share link
                </Button>
              )}

              {share === "creating" && (
                <Button
                  className="mt-6 min-h-[44px] px-6 text-sm uppercase opacity-70"
                  style={primaryBtn}
                  disabled
                  aria-busy="true"
                >
                  <Clock className="mr-2 h-4 w-4 animate-pulse" aria-hidden="true" /> Creating link
                </Button>
              )}

              {share === "ready" && (
                <div className="mt-6 d-in" aria-live="polite">
                  <Frame>
                    <div className="grid gap-6 p-6 sm:grid-cols-[1fr_auto] sm:items-center">
                      <div>
                        <Label htmlFor="share-url" className="text-xs uppercase tracking-[0.14em]">
                          Link for your clinician
                        </Label>
                        <Input
                          id="share-url"
                          readOnly
                          value={"https://diagnosai.app/shared/<share-token>"}
                          className="mt-2"
                          style={{ borderRadius: 0, borderColor: brand.primaryColor }}
                        />
                        <p className="mt-2 text-sm" style={muted}>
                          Created today. It stops working on 9 Jan 2027, and you can replace it any
                          time.
                        </p>
                        <div className="mt-4 flex flex-wrap gap-3">
                          <Button
                            className="min-h-[44px] px-5 text-sm uppercase"
                            style={primaryBtn}
                            onClick={() => setCopied(true)}
                          >
                            {copied ? <Check className="mr-2 h-4 w-4" aria-hidden="true" /> : null}
                            {copied ? "Link copied" : "Copy link"}
                          </Button>
                          <Button
                            className="min-h-[44px] px-5 text-sm uppercase"
                            style={ghostBtn}
                            onClick={() => {
                              setShare("creating");
                              setCopied(false);
                            }}
                          >
                            Replace link
                          </Button>
                        </div>
                      </div>
                      <figure className="justify-self-center text-center">
                        <svg
                          viewBox="0 0 13 13"
                          width="128"
                          height="128"
                          role="img"
                          aria-label="QR code for your share link"
                          style={{ backgroundColor: brand.backgroundColor }}
                        >
                          {QR.map((row, y) =>
                            row.map((on, x) =>
                              on ? (
                                <rect
                                  key={x + "-" + y}
                                  x={x}
                                  y={y}
                                  width="1"
                                  height="1"
                                  fill={brand.primaryColor}
                                />
                              ) : null,
                            ),
                          )}
                        </svg>
                        <figcaption className="mt-3 text-sm" style={muted}>
                          Hold this up at the front desk
                        </figcaption>
                      </figure>
                    </div>
                  </Frame>
                  <p className="mt-5 text-sm" style={muted}>
                    Your clinician does not have the link yet?{" "}
                    <button
                      type="button"
                      className="underline underline-offset-4 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
                      style={{ outlineColor: brand.primaryColor, color: brand.primaryColor }}
                      onClick={() => navigate("sign-in")}
                    >
                      Open the clinician sign-in page
                    </button>
                  </p>
                </div>
              )}
            </section>
          )}
        </div>
      )}
    </div>
  );
}
