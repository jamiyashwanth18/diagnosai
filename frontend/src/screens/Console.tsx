// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataTable, DataForm } from "@/blocks";

const { Button, Label, Select, Badge, Table, THead, TBody, TR, TH, TD, Tabs, Stat, Empty } = UI;

const { Check, X, Bell, Clock, Trash, AlertCircle, CheckCircle } = Icons;

const TABS = [
  { key: "ingest", label: "Ingest" },
  { key: "patients", label: "Patients" },
  { key: "engine", label: "Engine" },
  { key: "demo", label: "Demo" },
];

const TYPES = [
  "Patient",
  "Encounter",
  "Condition",
  "Observation",
  "MedicationRequest",
  "Procedure",
  "DiagnosticReport",
  "DocumentReference",
];

const PERSONAS = [
  {
    id: "hero-01",
    identifier: "hero-01",
    patient: "Marcus Bell",
    label: "axSpA confirmed 2024",
    set: "Hero journey",
    loaded: "8 Dec 2026",
    cohort: false,
    byType: [1, 22, 9, 63, 14, 6, 11, 22],
    origins: { record: 96, claim: 44, told: 8 },
  },
  {
    id: "hero-02",
    identifier: "hero-02",
    patient: "Priya Raghunathan",
    label: "axSpA, carried a fibromyalgia label",
    set: "Hero journey",
    loaded: "8 Dec 2026",
    cohort: false,
    byType: [1, 19, 11, 54, 17, 4, 9, 16],
    origins: { record: 84, claim: 41, told: 6 },
  },
  {
    id: "hero-03",
    identifier: "hero-03",
    patient: "Dana Whitfield",
    label: "Osteitis condensans ilii look-alike",
    set: "Hero journey",
    loaded: "8 Dec 2026",
    cohort: false,
    byType: [1, 14, 6, 41, 8, 5, 12, 10],
    origins: { record: 62, claim: 33, told: 2 },
  },
  {
    id: "hero-04",
    identifier: "hero-04",
    patient: "Tomas Herrera",
    label: "Uveitis side door",
    set: "Hero journey",
    loaded: "9 Dec 2026",
    cohort: false,
    byType: [1, 17, 8, 46, 12, 7, 10, 11],
    origins: { record: 70, claim: 36, told: 6 },
  },
  {
    id: "hero-05",
    identifier: "hero-05",
    patient: "Grace Okoye",
    label: "Sparse reachable history",
    set: "Hero journey",
    loaded: "9 Dec 2026",
    cohort: false,
    byType: [1, 3, 1, 7, 2, 0, 3, 2],
    origins: { record: 12, claim: 7, told: 0 },
  },
  {
    id: "hero-06",
    identifier: "hero-06",
    patient: "Will Tanaka",
    label: "Fibromyalgia look-alike",
    set: "Hero journey",
    loaded: "9 Dec 2026",
    cohort: false,
    byType: [1, 16, 7, 44, 18, 3, 8, 7],
    origins: { record: 66, claim: 32, told: 6 },
  },
  {
    id: "hero-07",
    identifier: "hero-07",
    patient: "Rosa Lindqvist",
    label: "Workup negative, flag lowered",
    set: "Hero journey",
    loaded: "10 Dec 2026",
    cohort: false,
    byType: [1, 18, 9, 52, 13, 8, 14, 11],
    origins: { record: 80, claim: 40, told: 6 },
  },
  {
    id: "cohort-0412",
    identifier: "cohort-0412",
    patient: "Cohort patient 0412",
    label: "Labelled positive",
    set: "Metrics cohort",
    loaded: "10 Dec 2026",
    cohort: true,
    byType: [1, 12, 6, 38, 10, 4, 9, 8],
    origins: { record: 58, claim: 30, told: 0 },
  },
];

const COLUMNS = [
  { key: "identifier", label: "Persona" },
  { key: "patient", label: "Patient" },
  { key: "label", label: "Label" },
  { key: "set", label: "Set" },
  { key: "resources", label: "Resources" },
  { key: "loaded", label: "Loaded" },
];

const BUNDLES = [
  "hero-08-ingrid-sorensen.fhir.json",
  "hero-07-rosa-lindqvist.fhir.json (re-load)",
  "cohort-batch-07.ndjson",
];
const CLAIMS = [
  "None supplied",
  "hero-08-claims-2018-2026.json",
  "cohort-batch-07-claims.json",
  "hero-08-claims-truncated.json",
];

const INGEST_FIELDS = [
  { key: "bundle", label: "FHIR R4 bundle", type: "select", required: true, options: BUNDLES },
  { key: "claims", label: "Claims file", type: "select", options: CLAIMS },
  {
    key: "persona_identifier",
    label: "Persona identifier",
    required: true,
    placeholder: "For example hero-08",
  },
  {
    key: "patient",
    label: "Patient display name",
    required: true,
    placeholder: "For example Ingrid Sorensen",
  },
  {
    key: "label",
    label: "Label (metrics cohort only)",
    placeholder: "Leave blank for a hero journey",
  },
  { key: "is_cohort_member", label: "Add to the metrics cohort", type: "switch" },
];

const STEPS = [
  "Validate FHIR R4 and claims format",
  "Store canonical resources with source origin",
  "Extract signals from report and note text",
  "Score with the axSpA condition pack",
  "Build the clinician case summary",
];

const REPLAY = {
  "hero-01": {
    name: "Marcus Bell",
    lead: "2 years 7 months",
    actual: [
      "Mar 2019. Urgent care, Kalamazoo: back strain, rest and ibuprofen",
      "Nov 2021. Eight physiotherapy visits, no imaging ordered",
      "Oct 2024. Rheumatology referral, axSpA confirmed",
    ],
    copilot: [
      "Mar 2022. Flagged High: night pain waking him, clear NSAID response",
      "Mar 2022. Suggested workup: HLA-B27, CRP, SI-joint MRI",
      "Jun 2022. Simulated confirmation window opens",
    ],
    missed: [
      "Two emergency visits for back pain 14 months apart, in two health systems",
      "An HLA-B27 result sitting in a 2020 claim, never read beside the physio course",
      "Morning stiffness over 45 minutes written twice in nurse triage notes",
    ],
  },
  "hero-02": {
    name: "Priya Raghunathan",
    lead: "1 year 9 months",
    actual: [
      "Jun 2021. Fibromyalgia recorded after a 12-minute visit",
      "Feb 2023. Second opinion, same label repeated",
      "Nov 2024. Inflammatory back pain finally queried",
    ],
    copilot: [
      "May 2023. Flagged Moderate, fibromyalgia named as the conflicting label",
      "May 2023. Suggested workup: CRP, ESR, HLA-B27",
      "Aug 2023. Simulated confirmation window opens",
    ],
    missed: [
      "Alternating buttock pain described in three separate notes",
      "A 2022 psoriasis code in a dermatology claim from another network",
    ],
  },
  "hero-04": {
    name: "Tomas Herrera",
    lead: "2 years 2 months",
    actual: [
      "Apr 2022. Acute anterior uveitis treated by ophthalmology, no onward referral",
      "Sep 2023. Recurrent uveitis, same clinic, same plan",
      "Dec 2025. Back pain brought to a new primary care clinician",
    ],
    copilot: [
      "Oct 2023. Flagged after intake, uveitis cited as top evidence",
      "Oct 2023. Suggested workup: HLA-B27, SI-joint MRI, rheumatology referral",
      "Jan 2024. Simulated confirmation window opens",
    ],
    missed: [
      "Two uveitis episodes 17 months apart, never linked to the back pain notes",
      "NSAID response recorded by a pharmacy claim, not by any clinician",
    ],
  },
};

const METRICS_A = {
  stamp: "9 Dec 2026, 14:20",
  scored: "212",
  lead: "26 months",
  traced: "428 of 428",
  caught: "74 of 88",
};
const METRICS_B = {
  stamp: "just now",
  scored: "214",
  lead: "27 months",
  traced: "431 of 431",
  caught: "75 of 89",
};

const PACKS = [
  {
    id: "axspa-1-4",
    name: "Axial spondyloarthritis",
    version: "v1.4",
    active: true,
    rules: 9,
    signals: 14,
    criteria: "ASAS and SPARTAN",
  },
  {
    id: "psa-0-3",
    name: "Psoriatic arthritis",
    version: "v0.3 draft",
    active: false,
    rules: 6,
    signals: 11,
    criteria: "CASPAR",
  },
];

const CSS =
  "@keyframes dcIn{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}.dc-in{animation:dcIn .22s ease-out}@media (prefers-reduced-motion:reduce){.dc-in{animation:none}}";

const Frame = ({ children, className = "" }) => (
  <div style={{ border: "1px solid " + brand.primaryColor }}>
    <div className={className} style={{ border: "1px solid " + brand.accentColor, margin: "3px" }}>
      {children}
    </div>
  </div>
);

const Rule = () => (
  <div className="flex items-center gap-3 py-1" aria-hidden="true">
    <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
    <span className="h-1.5 w-1.5 rotate-45" style={{ backgroundColor: brand.accentColor }} />
    <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
  </div>
);

const Head = ({ children, as = "h2", className = "" }) => {
  const T = as;
  return (
    <T
      className={"uppercase " + className}
      style={{ fontFamily: brand.fontHeading, letterSpacing: "0.16em" }}
    >
      {children}
    </T>
  );
};

const Tag = ({ children }) => (
  <Badge
    className="rounded-none px-2 py-1 text-xs"
    style={{
      border: "1px solid " + brand.primaryColor,
      backgroundColor: "transparent",
      color: brand.primaryColor,
      fontVariantNumeric: "tabular-nums",
    }}
  >
    {children}
  </Badge>
);

export default function Screen() {
  const navigate = useNavigate();
  const [tab, setTab] = React.useState("ingest");
  const [people, setPeople] = React.useState(PERSONAS);
  const [selected, setSelected] = React.useState(null);
  const [confirming, setConfirming] = React.useState(false);
  const [notice, setNotice] = React.useState("");
  const [job, setJob] = React.useState(null);
  const [kept, setKept] = React.useState({});
  const [packs, setPacks] = React.useState(PACKS);
  const [credential, setCredential] = React.useState(null);
  const [replayId, setReplayId] = React.useState("hero-01");
  const [metrics, setMetrics] = React.useState(METRICS_A);
  const [metricsState, setMetricsState] = React.useState("ready");

  const status = job ? job.status : null;

  React.useEffect(() => {
    if (status !== "running") return;
    const id = setInterval(() => {
      setJob((j) => {
        if (!j || j.status !== "running") return j;
        const ticks = j.ticks + 1;
        const step = Math.floor(ticks / 3);
        return step >= STEPS.length
          ? { ...j, ticks, step: STEPS.length, status: "done" }
          : { ...j, ticks, step };
      });
    }, 400);
    return () => clearInterval(id);
  }, [status]);

  React.useEffect(() => {
    if (status === "done" && job && job.persona) {
      setPeople((p) => (p.some((x) => x.id === job.persona.id) ? p : [job.persona, ...p]));
    }
  }, [status]);

  React.useEffect(() => {
    if (metricsState !== "computing") return;
    const t = setTimeout(() => {
      setMetrics(METRICS_B);
      setMetricsState("ready");
    }, 1200);
    return () => clearTimeout(t);
  }, [metricsState]);

  React.useEffect(() => {
    if (!selected) return;
    const onKey = (e) => {
      if (e.key === "Escape") {
        setSelected(null);
        setConfirming(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [selected]);

  const rows = people.map((p) => ({ ...p, resources: p.byType.reduce((a, b) => a + b, 0) }));
  const primaryBtn = {
    backgroundColor: brand.primaryColor,
    color: brand.accentColor,
    borderRadius: 0,
    outlineColor: brand.primaryColor,
  };
  const ghostBtn = {
    backgroundColor: "transparent",
    color: brand.primaryColor,
    border: "1px solid " + brand.primaryColor,
    borderRadius: 0,
    outlineColor: brand.primaryColor,
  };
  const focus =
    "min-h-[44px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";

  const runIngest = (v) => {
    setKept(v);
    const bad = String(v.claims || "").includes("truncated");
    if (bad) {
      setJob({ status: "error", file: v.claims, ticks: 0, step: 0 });
      return;
    }
    const cohort = v.is_cohort_member === true || v.is_cohort_member === "true";
    setJob({
      status: "running",
      ticks: 0,
      step: 0,
      bundle: v.bundle,
      persona: {
        id: v.persona_identifier,
        identifier: v.persona_identifier,
        patient: v.patient,
        label: v.label ? v.label : "No label supplied",
        set: cohort ? "Metrics cohort" : "Hero journey",
        loaded: "10 Dec 2026",
        cohort,
        byType: [1, 15, 7, 48, 11, 5, 9, 12],
        origins: { record: 72, claim: 30, told: 6 },
      },
    });
  };

  const removePerson = (p) => {
    setPeople(people.filter((x) => x.id !== p.id));
    setNotice(
      p.identifier +
        " " +
        p.patient +
        " removed. " +
        p.byType.reduce((a, b) => a + b, 0) +
        " records deleted from the worklist and the timeline.",
    );
    setSelected(null);
    setConfirming(false);
  };

  const activePack = packs.find((p) => p.active);
  const elapsed = job ? (job.ticks * 0.4).toFixed(1) : "0.0";

  return (
    <div
      className="mx-auto max-w-5xl px-4 py-8"
      style={{
        fontFamily: brand.fontBody,
        color: brand.primaryColor,
        backgroundColor: brand.backgroundColor,
      }}
    >
      <style>{CSS}</style>

      <header className="mx-auto max-w-2xl text-center">
        <Head as="h1" className="text-3xl sm:text-4xl font-semibold">
          Demo &amp; data console
        </Head>
        <p className="mt-4 text-base leading-relaxed" style={{ color: brand.neutralColor }}>
          Load the supplied synthetic bundles, keep the persona set clean, and run the demo from one
          place.
        </p>
        <div className="mt-5">
          <Rule />
        </div>
        <p className="mt-3 text-sm" style={{ fontVariantNumeric: "tabular-nums" }}>
          {people.length} patients loaded ·{" "}
          {activePack ? activePack.name + " " + activePack.version : "No pack loaded"} active ·
          Report extraction {credential ? "ready" : "paused, no credential"}
        </p>
      </header>

      <div className="mt-8">
        <Tabs tabs={TABS} active={tab} onChange={setTab} />
      </div>

      {tab === "ingest" && (
        <section className="mt-8 grid gap-8 lg:grid-cols-5" aria-label="Ingest supplied files">
          <div className="lg:col-span-3">
            <Head as="h2" className="text-lg font-semibold">
              Run an ingest
            </Head>
            <p className="mt-2 mb-5 text-sm" style={{ color: brand.neutralColor }}>
              Files are supplied externally. The console reads them, it never generates data.
            </p>
            {job && job.status === "error" && (
              <Frame className="dc-in mb-5 p-4">
                <div className="flex gap-3">
                  <AlertCircle size={18} aria-hidden="true" className="mt-0.5 shrink-0" />
                  <div className="text-sm leading-relaxed">
                    <p className="font-semibold">Ingestion stopped. Nothing was written.</p>
                    <p className="mt-1" style={{ color: brand.neutralColor }}>
                      {job.file} ends mid-record at line 2,184: claim 61 carries no service date, so
                      it is not valid claims format. No partial patient was left behind.
                    </p>
                    <p className="mt-1">
                      Pick the full export or drop the claims file, then run it again. Your
                      selections are kept below.
                    </p>
                  </div>
                </div>
              </Frame>
            )}
            <Frame className="p-5">
              <DataForm
                fields={INGEST_FIELDS}
                defaultValues={kept}
                submitLabel="Ingest and score"
                successMessage=""
                onSubmit={runIngest}
              />
            </Frame>
          </div>

          <div className="lg:col-span-2">
            <Head as="h2" className="text-lg font-semibold">
              Run monitor
            </Head>
            <p className="mt-2 mb-5 text-sm" style={{ color: brand.neutralColor }}>
              Ingest to clinician summary, timed.
            </p>
            <Frame className="p-5">
              {!job && (
                <Empty
                  title="No ingest running"
                  description="Choose a supplied bundle and run it. Every step and the time to a clinician case summary show up here."
                />
              )}
              {job && job.status === "error" && (
                <div className="text-sm">
                  <p className="font-semibold">Run rejected at step 1</p>
                  <p className="mt-2 leading-relaxed" style={{ color: brand.neutralColor }}>
                    Validation failed, so storing, extraction and scoring never started.
                  </p>
                </div>
              )}
              {job && job.status !== "error" && (
                <div>
                  <p
                    className="text-4xl font-semibold"
                    style={{ fontVariantNumeric: "tabular-nums" }}
                  >
                    {elapsed}s
                  </p>
                  <p
                    className="mt-1 text-sm"
                    style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
                  >
                    Target: under 60s for one persona
                  </p>
                  <div className="my-4">
                    <Rule />
                  </div>
                  <ol className="space-y-3 text-sm">
                    {STEPS.map((s, i) => {
                      const done = i < job.step,
                        now = i === job.step && job.status === "running";
                      return (
                        <li key={s} className="flex gap-3" aria-current={now ? "step" : undefined}>
                          <span className="mt-0.5 shrink-0">
                            {done ? (
                              <Check size={16} aria-hidden="true" />
                            ) : now ? (
                              <Clock size={16} aria-hidden="true" />
                            ) : (
                              <span
                                className="block h-1.5 w-1.5 rotate-45"
                                style={{ backgroundColor: brand.neutralColor }}
                                aria-hidden="true"
                              />
                            )}
                          </span>
                          <span
                            style={{ color: done || now ? brand.primaryColor : brand.neutralColor }}
                          >
                            {s}
                            {done ? " — done" : now ? " — running" : " — waiting"}
                          </span>
                        </li>
                      );
                    })}
                  </ol>
                  {job.status === "done" && (
                    <div className="dc-in mt-5">
                      <Rule />
                      <p className="mt-3 text-sm leading-relaxed">
                        108 resources stored for {job.persona.patient}, tagged 72 Record, 30
                        Insurance claim, 6 You told us.
                      </p>
                      <div className="mt-4 flex flex-wrap gap-3">
                        <Button
                          className={focus}
                          style={primaryBtn}
                          onClick={() => navigate("case-summary")}
                        >
                          Open case summary
                        </Button>
                        <Button
                          className={focus}
                          style={ghostBtn}
                          onClick={() => {
                            setJob(null);
                            setKept({});
                          }}
                        >
                          Run another file
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </Frame>
          </div>
        </section>
      )}

      {tab === "patients" && (
        <section className="mt-8" aria-label="Ingested patients">
          <Head as="h2" className="text-lg font-semibold">
            Ingested patients
          </Head>
          <p className="mt-2 mb-5 text-sm" style={{ color: brand.neutralColor }}>
            Open a row to see its stored FHIR R4 resources and source tags, or remove it before a
            demo.
          </p>
          {notice && (
            <Frame className="dc-in mb-5 p-4">
              <p className="flex items-center gap-2 text-sm">
                <CheckCircle size={16} aria-hidden="true" />
                {notice}
              </p>
            </Frame>
          )}
          <DataTable
            columns={COLUMNS}
            rows={rows}
            searchKeys={["identifier", "patient", "label"]}
            filterKey="set"
            pageSize={6}
            emptyText="No patients are loaded. Run an ingest on the Ingest tab to put a persona back."
            onRowClick={(r) => {
              setSelected(r);
              setConfirming(false);
            }}
          />

          {selected && (
            <div className="dc-in mt-8">
              <Frame className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <Head as="h3" className="text-base font-semibold">
                      {selected.identifier} · {selected.patient}
                    </Head>
                    <p className="mt-1 text-sm" style={{ color: brand.neutralColor }}>
                      {selected.label} · loaded {selected.loaded} · {selected.set}
                    </p>
                  </div>
                  <Button
                    aria-label="Close patient detail"
                    className="min-h-[44px] min-w-[44px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
                    style={ghostBtn}
                    onClick={() => {
                      setSelected(null);
                      setConfirming(false);
                    }}
                  >
                    <X size={16} aria-hidden="true" />
                  </Button>
                </div>
                <div className="my-4">
                  <Rule />
                </div>
                <div className="grid gap-6 md:grid-cols-5">
                  <div className="md:col-span-3">
                    <Table style={{ fontVariantNumeric: "tabular-nums" }}>
                      <THead>
                        <TR>
                          <TH>FHIR R4 resource type</TH>
                          <TH className="text-right">Stored</TH>
                        </TR>
                      </THead>
                      <TBody>
                        {TYPES.map((t, i) => (
                          <TR key={t}>
                            <TD>{t}</TD>
                            <TD className="text-right">{selected.byType[i]}</TD>
                          </TR>
                        ))}
                      </TBody>
                    </Table>
                  </div>
                  <div className="md:col-span-2 text-sm">
                    <p className="font-semibold">Source tags kept on every record</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Tag>Record {selected.origins.record}</Tag>
                      <Tag>Insurance claim {selected.origins.claim}</Tag>
                      <Tag>You told us {selected.origins.told}</Tag>
                    </div>
                    <p className="mt-3 leading-relaxed" style={{ color: brand.neutralColor }}>
                      {selected.origins.told === 0
                        ? "No intake answers yet, so nothing is tagged You told us."
                        : "Intake answers are stored as patient-reported data and sit in the same timeline."}
                    </p>
                    <div className="mt-5 flex flex-wrap gap-3">
                      <Button
                        className={focus}
                        style={ghostBtn}
                        onClick={() => navigate("health-story")}
                      >
                        Open timeline
                      </Button>
                      <Button
                        className={focus}
                        style={ghostBtn}
                        onClick={() => navigate("case-summary")}
                      >
                        Open case summary
                      </Button>
                    </div>
                  </div>
                </div>
                <div className="my-4">
                  <Rule />
                </div>
                {selected.cohort ? (
                  <p className="text-sm leading-relaxed" style={{ color: brand.neutralColor }}>
                    Metrics cohort patients cannot be removed here, because the lead-time numbers
                    are computed over the whole labelled set. The cohort owner, Elena Vasquez, can
                    release this patient from cohort settings.
                  </p>
                ) : confirming ? (
                  <div className="dc-in">
                    <p className="text-sm">
                      Remove {selected.identifier} and all{" "}
                      {selected.byType.reduce((a, b) => a + b, 0)} of its records? It leaves the
                      worklist and the timeline straight away.
                    </p>
                    <div className="mt-4 flex flex-wrap gap-3">
                      <Button
                        className={focus}
                        style={primaryBtn}
                        onClick={() => removePerson(selected)}
                      >
                        Remove patient and records
                      </Button>
                      <Button
                        className={focus}
                        style={ghostBtn}
                        onClick={() => setConfirming(false)}
                      >
                        Keep this patient
                      </Button>
                    </div>
                  </div>
                ) : (
                  <Button className={focus} style={ghostBtn} onClick={() => setConfirming(true)}>
                    <Trash size={14} aria-hidden="true" /> Remove patient
                  </Button>
                )}
              </Frame>
            </div>
          )}
        </section>
      )}

      {tab === "engine" && (
        <section className="mt-8 grid gap-8 lg:grid-cols-2" aria-label="Engine configuration">
          <div>
            <Head as="h2" className="text-lg font-semibold">
              Condition packs
            </Head>
            <p className="mt-2 mb-5 text-sm" style={{ color: brand.neutralColor }}>
              Rules, signals and criteria come from pack configuration. Loading a different pack
              changes no engine code.
            </p>
            <ul className="space-y-4">
              {packs.map((p) => (
                <li key={p.id}>
                  <Frame className="p-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <p className="font-semibold">
                          {p.name}{" "}
                          <span style={{ fontVariantNumeric: "tabular-nums" }}>{p.version}</span>
                        </p>
                        <p
                          className="mt-1 text-sm"
                          style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
                        >
                          {p.rules} rules · {p.signals} signals · {p.criteria} criteria
                        </p>
                      </div>
                      {p.active ? (
                        <Tag>
                          <Check size={12} aria-hidden="true" className="mr-1 inline" />
                          Active
                        </Tag>
                      ) : (
                        <Button
                          className={focus}
                          style={ghostBtn}
                          onClick={() =>
                            setPacks(packs.map((x) => ({ ...x, active: x.id === p.id })))
                          }
                        >
                          Load this pack
                        </Button>
                      )}
                    </div>
                  </Frame>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <Head as="h2" className="text-lg font-semibold">
              Report-text extraction
            </Head>
            <p className="mt-2 mb-5 text-sm" style={{ color: brand.neutralColor }}>
              Only the text of diagnostic reports and clinical notes is read. No imaging pixels are
              processed.
            </p>
            <Frame className="p-5">
              {credential ? (
                <div className="dc-in text-sm">
                  <p className="flex items-center gap-2 font-semibold">
                    <CheckCircle size={16} aria-hidden="true" />
                    Credential set for this session
                  </p>
                  <p
                    className="mt-2"
                    style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
                  >
                    Stored masked · set 10 Dec 2026 · extraction runs on the next ingest
                  </p>
                  <Button
                    className={focus + " mt-4"}
                    style={ghostBtn}
                    onClick={() => setCredential(null)}
                  >
                    Clear credential
                  </Button>
                </div>
              ) : (
                <div>
                  <p className="flex items-start gap-2 text-sm leading-relaxed">
                    <AlertCircle size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
                    <span>
                      Extraction is paused: no credential is configured. Sacroiliitis wording and
                      inflammatory back pain in free text will not reach scoring until one is set.
                    </span>
                  </p>
                  <div className="my-4">
                    <Rule />
                  </div>
                  <DataForm
                    fields={[
                      {
                        key: "api_key",
                        label: "Extraction API credential",
                        type: "password",
                        required: true,
                        placeholder: "<your-api-key>",
                      },
                    ]}
                    submitLabel="Save credential"
                    successMessage="Credential saved for this session."
                    onSubmit={() => setCredential(true)}
                  />
                </div>
              )}
            </Frame>
          </div>
        </section>
      )}

      {tab === "demo" && (
        <section className="mt-8" aria-label="Odyssey replay and cohort metrics">
          <Head as="h2" className="text-lg font-semibold">
            Odyssey replay
          </Head>
          <div className="mt-4 max-w-sm">
            <Label htmlFor="replay-persona">Persona</Label>
            <Select
              id="replay-persona"
              className="mt-2 rounded-none"
              value={replayId}
              onChange={(e) => setReplayId(e.target.value)}
              style={{ outlineColor: brand.primaryColor }}
            >
              {Object.keys(REPLAY).map((k) => (
                <option key={k} value={k}>
                  {k} · {REPLAY[k].name}
                </option>
              ))}
            </Select>
          </div>
          <div className="mt-6">
            <Frame className="p-5">
              <p
                className="text-center text-sm uppercase"
                style={{ letterSpacing: "0.16em", color: brand.neutralColor }}
              >
                Lead time gained
              </p>
              <p
                className="mt-1 text-center text-3xl font-semibold"
                style={{ fontVariantNumeric: "tabular-nums" }}
              >
                {REPLAY[replayId].lead}
              </p>
              <div className="my-5">
                <Rule />
              </div>
              <div className="grid gap-6 md:grid-cols-2">
                <div>
                  <Head as="h3" className="text-sm font-semibold">
                    What happened
                  </Head>
                  <ol
                    className="mt-3 space-y-3 text-sm leading-relaxed"
                    style={{ color: brand.neutralColor }}
                  >
                    {REPLAY[replayId].actual.map((t) => (
                      <li
                        key={t}
                        style={{
                          borderLeft: "1px solid " + brand.neutralColor,
                          paddingLeft: "12px",
                        }}
                      >
                        {t}
                      </li>
                    ))}
                  </ol>
                </div>
                <div>
                  <Head as="h3" className="text-sm font-semibold">
                    With the copilot
                  </Head>
                  <ol className="mt-3 space-y-3 text-sm leading-relaxed">
                    {REPLAY[replayId].copilot.map((t) => (
                      <li
                        key={t}
                        style={{
                          borderLeft: "1px solid " + brand.accentColor,
                          paddingLeft: "12px",
                        }}
                      >
                        {t}
                      </li>
                    ))}
                  </ol>
                </div>
              </div>
              <div className="my-5">
                <Rule />
              </div>
              <Head as="h3" className="text-sm font-semibold">
                Facts nobody connected
              </Head>
              <ul className="mt-3 space-y-2 text-sm leading-relaxed">
                {REPLAY[replayId].missed.map((t) => (
                  <li key={t} className="flex gap-2">
                    <span
                      className="mt-2 h-1.5 w-1.5 shrink-0 rotate-45"
                      style={{ backgroundColor: brand.accentColor }}
                      aria-hidden="true"
                    />
                    {t}
                  </li>
                ))}
              </ul>
            </Frame>
          </div>

          <div className="mt-10 flex flex-wrap items-end justify-between gap-4">
            <div>
              <Head as="h2" className="text-lg font-semibold">
                Cohort metrics
              </Head>
              <p
                className="mt-2 text-sm"
                style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
              >
                {metricsState === "computing"
                  ? "Scoring the labelled cohort again."
                  : "Computed " + metrics.stamp + " from the last full scoring run."}
              </p>
            </div>
            <Button
              className={focus}
              style={ghostBtn}
              disabled={metricsState === "computing"}
              onClick={() => setMetricsState("computing")}
            >
              {metricsState === "computing" ? "Recomputing" : "Recompute over cohort"}
            </Button>
          </div>
          <div
            className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
            style={{ fontVariantNumeric: "tabular-nums" }}
          >
            {metricsState === "computing"
              ? [0, 1, 2, 3].map((i) => (
                  <Frame key={i} className="p-4">
                    <div
                      className="h-4 w-24"
                      style={{ backgroundColor: brand.accentColor, opacity: 0.35 }}
                    />
                    <div
                      className="mt-3 h-7 w-16"
                      style={{ backgroundColor: brand.neutralColor, opacity: 0.25 }}
                    />
                  </Frame>
                ))
              : [
                  { label: "Cohort patients scored", value: metrics.scored, hint: "labelled set" },
                  {
                    label: "Median lead time gained",
                    value: metrics.lead,
                    hint: "flag to simulated diagnosis",
                  },
                  {
                    label: "Flags linked to source",
                    value: metrics.traced,
                    hint: "every flag traced",
                  },
                  {
                    label: "Labelled positives flagged",
                    value: metrics.caught,
                    hint: "High or Moderate",
                  },
                ].map((m) => (
                  <Frame key={m.label} className="p-4">
                    <Stat label={m.label} value={m.value} hint={m.hint} />
                  </Frame>
                ))}
          </div>
          <div className="mt-6">
            <Button className={focus} style={primaryBtn} onClick={() => navigate("worklist")}>
              Open the clinician worklist
            </Button>
          </div>
        </section>
      )}
    </div>
  );
}
