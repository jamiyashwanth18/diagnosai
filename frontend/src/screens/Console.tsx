// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";
import { DataTable, DataForm } from "@/blocks";

const { Button, Label, Select, Input, Badge, Table, THead, TBody, TR, TH, TD, Tabs, Stat, Empty } =
  UI;

const { Check, X, Bell, Clock, Trash, AlertCircle, CheckCircle } = Icons;

const TABS = [
  { key: "ingest", label: "Ingest" },
  { key: "patients", label: "Patients" },
  { key: "engine", label: "Engine" },
  { key: "demo", label: "Demo" },
];

// AC-015: the patient list shows persona identifier and label where present.
const COLUMNS = [
  { key: "identifier", label: "Persona" },
  { key: "label", label: "Label" },
];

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
  const [patients, setPatients] = React.useState([]);
  const [patientsState, setPatientsState] = React.useState("loading");
  const [selectedId, setSelectedId] = React.useState(null);
  const [resources, setResources] = React.useState([]);
  const [resourcesState, setResourcesState] = React.useState("ready");
  const [confirming, setConfirming] = React.useState(false);
  const [deleting, setDeleting] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState("");
  const [notice, setNotice] = React.useState("");
  const [job, setJob] = React.useState(null);
  const [bundleFile, setBundleFile] = React.useState(null);
  const [claimsFile, setClaimsFile] = React.useState(null);
  const [personaId, setPersonaId] = React.useState("");
  const [cohortFile, setCohortFile] = React.useState(false);
  const [submitting, setSubmitting] = React.useState(false);
  const [ingestError, setIngestError] = React.useState("");
  const [packs, setPacks] = React.useState(PACKS);
  const [credential, setCredential] = React.useState(null);
  const [replayPatientId, setReplayPatientId] = React.useState("");
  const [replay, setReplay] = React.useState(null);
  const [replayState, setReplayState] = React.useState("idle");
  const [metrics, setMetrics] = React.useState(null);
  const [metricsState, setMetricsState] = React.useState("loading");

  const jobId = job ? job.id : null;
  const jobStatus = job ? job.status : null;

  // AC-010/AC-011: poll the ingest job until the pipeline reaches a terminal state, so
  // progress (its current step) shows up without the clinician having to refresh.
  React.useEffect(() => {
    if (!jobId || jobStatus === "completed" || jobStatus === "failed") return undefined;
    let cancelled = false;
    const poll = async () => {
      const { data } = await api.GET("/ingest/{job_id}", { params: { path: { job_id: jobId } } });
      if (cancelled || !data) return;
      setJob({ id: jobId, status: data.status, step: data.step });
    };
    poll();
    const id = setInterval(poll, 1000);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [jobId, jobStatus]);

  // AC-066: lead-time and flag-traceability metrics computed over the scored labeled
  // cohort, fetched when the metrics view (the Demo tab) is opened.
  React.useEffect(() => {
    if (tab !== "demo") return undefined;
    let cancelled = false;
    setMetricsState("loading");
    (async () => {
      const { data, error } = await api.GET("/cohort/metrics");
      if (cancelled) return;
      if (error || !data) {
        setMetricsState("error");
        return;
      }
      setMetrics(data);
      setMetricsState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [tab]);

  React.useEffect(() => {
    if (!selectedId) return;
    const onKey = (e) => {
      if (e.key === "Escape") {
        setSelectedId(null);
        setConfirming(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [selectedId]);

  // AC-015/AC-063: list the ingested patients with persona identifier and label where
  // present; the demo tab's replay picker also needs this list.
  React.useEffect(() => {
    if (tab !== "patients" && tab !== "demo") return undefined;
    let cancelled = false;
    setPatientsState("loading");
    (async () => {
      const { data, error } = await api.GET("/patients");
      if (cancelled) return;
      if (error || !data) {
        setPatientsState("error");
        return;
      }
      setPatients(data.patients || []);
      setPatientsState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [tab]);

  // AC-016: open a patient to see their stored resources and source tags.
  React.useEffect(() => {
    if (!selectedId) return undefined;
    let cancelled = false;
    setResourcesState("loading");
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/timeline", {
        params: { path: { patient_id: selectedId } },
      });
      if (cancelled) return;
      if (error || !data) {
        setResourcesState("error");
        return;
      }
      setResources(data.timeline.filter((item) => item.resourceType));
      setResourcesState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  // AC-063: default the replay picker to the first loaded patient once the list is in.
  React.useEffect(() => {
    if (tab !== "demo" || patientsState !== "ready" || replayPatientId) return;
    if (patients.length > 0) setReplayPatientId(patients[0].id);
  }, [tab, patientsState, patients, replayPatientId]);

  // AC-063/AC-064: load the side-by-side odyssey replay for the selected patient.
  React.useEffect(() => {
    if (!replayPatientId) return undefined;
    let cancelled = false;
    setReplayState("loading");
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/odyssey-replay", {
        params: { path: { patient_id: replayPatientId } },
      });
      if (cancelled) return;
      if (error || !data) {
        setReplayState("error");
        return;
      }
      setReplay(data);
      setReplayState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [replayPatientId]);

  const selected = patients.find((p) => p.id === selectedId) || null;
  const rows = patients.map((p) => ({ id: p.id, identifier: p.personaId || p.id, label: p.label }));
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

  const runIngest = async (e) => {
    e.preventDefault();
    if (submitting || !bundleFile || !claimsFile) return;
    setSubmitting(true);
    setIngestError("");
    setJob(null);
    const { data, error } = await api.POST("/ingest", {
      body: {
        bundle: bundleFile,
        claims: claimsFile,
        persona: cohortFile ? null : personaId,
      },
    });
    setSubmitting(false);
    if (error || !data) {
      // AC-012/NFR-015: identify the problem and make clear nothing partial was kept.
      setIngestError(
        (error && error.detail) ||
          "The uploaded file is not a valid FHIR R4 bundle or claims format. No partial record was stored.",
      );
      return;
    }
    setJob({ id: data.job_id, status: "running", step: null });
  };

  // AC-017: remove a patient and their records so they no longer appear in the worklist
  // or the timeline.
  const removePatient = async (p) => {
    setDeleting(true);
    setDeleteError("");
    const { error } = await api.DELETE("/patients/{patient_id}", {
      params: { path: { patient_id: p.id } },
    });
    setDeleting(false);
    if (error) {
      setDeleteError("The patient could not be removed. Try again.");
      return;
    }
    setPatients(patients.filter((x) => x.id !== p.id));
    setNotice(
      (p.personaId || p.id) +
        " removed. The patient and their records no longer appear in the worklist or the timeline.",
    );
    setSelectedId(null);
    setConfirming(false);
  };

  const activePack = packs.find((p) => p.active);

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
          {patients.length} patients loaded ·{" "}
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
            {ingestError && (
              <Frame className="dc-in mb-5 p-4">
                <div className="flex gap-3">
                  <AlertCircle size={18} aria-hidden="true" className="mt-0.5 shrink-0" />
                  <div className="text-sm leading-relaxed">
                    <p className="font-semibold">Ingestion rejected. Nothing was written.</p>
                    <p className="mt-1" style={{ color: brand.neutralColor }}>
                      {ingestError}
                    </p>
                    <p className="mt-1">
                      No partial record was stored. Fix the file and run it again.
                    </p>
                  </div>
                </div>
              </Frame>
            )}
            <Frame className="p-5">
              <form className="space-y-5" onSubmit={runIngest}>
                <div>
                  <Label htmlFor="dc-bundle">FHIR R4 bundle *</Label>
                  <input
                    id="dc-bundle"
                    data-testid="bundle-file-input"
                    type="file"
                    className="mt-2 block w-full text-sm"
                    onChange={(e) => setBundleFile(e.target.files && e.target.files[0])}
                  />
                </div>
                <div>
                  <Label htmlFor="dc-claims">Claims file *</Label>
                  <input
                    id="dc-claims"
                    data-testid="claims-file-input"
                    type="file"
                    className="mt-2 block w-full text-sm"
                    onChange={(e) => setClaimsFile(e.target.files && e.target.files[0])}
                  />
                </div>
                <div className="flex items-center gap-3">
                  <input
                    id="dc-cohort"
                    data-testid="cohort-file-switch"
                    role="switch"
                    type="checkbox"
                    checked={cohortFile}
                    onChange={(e) => setCohortFile(e.target.checked)}
                  />
                  <Label htmlFor="dc-cohort">This is a labeled metrics cohort file</Label>
                </div>
                {!cohortFile && (
                  <div>
                    <Label htmlFor="dc-persona">Persona identifier *</Label>
                    <Input
                      id="dc-persona"
                      data-testid="persona-identifier-input"
                      placeholder="For example hero-08"
                      className="mt-2"
                      value={personaId}
                      onChange={(e) => setPersonaId(e.target.value)}
                    />
                  </div>
                )}
                <Button
                  type="submit"
                  data-testid="run-ingest-btn"
                  className={focus}
                  style={primaryBtn}
                  disabled={submitting}
                >
                  {submitting ? "Ingesting..." : "Ingest"}
                </Button>
              </form>
            </Frame>
          </div>

          <div className="lg:col-span-2">
            <Head as="h2" className="text-lg font-semibold">
              Run monitor
            </Head>
            <p className="mt-2 mb-5 text-sm" style={{ color: brand.neutralColor }}>
              Ingest job status and current step, polled until the pipeline finishes.
            </p>
            <Frame className="p-5">
              {!job && (
                <Empty
                  title="No ingest running"
                  description="Choose a supplied bundle and claims file and run it. Its status and current step show up here."
                />
              )}
              {job && (
                <div className="text-sm">
                  <p>
                    Job <span style={{ fontVariantNumeric: "tabular-nums" }}>{job.id}</span>:{" "}
                    <span data-testid="job-status">{job.status}</span>
                  </p>
                  {job.step && (
                    <p className="mt-1" style={{ color: brand.neutralColor }}>
                      Current step: {job.step}
                    </p>
                  )}
                  {job.status === "completed" && (
                    <div className="dc-in mt-5">
                      <Rule />
                      <p className="mt-3 leading-relaxed">
                        Ingestion completed. The patient and their resources are stored and
                        retrievable.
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
                            setBundleFile(null);
                            setClaimsFile(null);
                            setPersonaId("");
                          }}
                        >
                          Run another file
                        </Button>
                      </div>
                    </div>
                  )}
                  {job.status === "failed" && (
                    <p className="mt-3 leading-relaxed" style={{ color: brand.neutralColor }}>
                      The run was rejected, so storing, extraction and scoring never started.
                    </p>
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
          {deleteError && (
            <Frame className="dc-in mb-5 p-4">
              <p className="flex items-center gap-2 text-sm">
                <AlertCircle size={16} aria-hidden="true" />
                {deleteError}
              </p>
            </Frame>
          )}
          <DataTable
            columns={COLUMNS}
            rows={rows}
            searchKeys={["identifier", "label"]}
            pageSize={6}
            state={patientsState}
            emptyText="No patients are loaded. Run an ingest on the Ingest tab to put a persona back."
            onRowClick={(r) => {
              setSelectedId(r.id);
              setConfirming(false);
              setDeleteError("");
            }}
          />

          {selected && (
            <div className="dc-in mt-8">
              <Frame className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <Head as="h3" className="text-base font-semibold">
                      {selected.personaId || selected.id}
                    </Head>
                    {selected.label && (
                      <p className="mt-1 text-sm" style={{ color: brand.neutralColor }}>
                        {selected.label}
                      </p>
                    )}
                  </div>
                  <Button
                    aria-label="Close patient detail"
                    className="min-h-[44px] min-w-[44px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
                    style={ghostBtn}
                    onClick={() => {
                      setSelectedId(null);
                      setConfirming(false);
                    }}
                  >
                    <X size={16} aria-hidden="true" />
                  </Button>
                </div>
                <div className="my-4">
                  <Rule />
                </div>
                {resourcesState === "loading" && (
                  <p className="text-sm">Loading stored resources...</p>
                )}
                {resourcesState === "error" && (
                  <p className="text-sm">The stored resources did not load.</p>
                )}
                {resourcesState === "ready" && resources.length === 0 && (
                  <p className="text-sm" style={{ color: brand.neutralColor }}>
                    No stored resources yet for this patient.
                  </p>
                )}
                {resourcesState === "ready" && resources.length > 0 && (
                  <Table style={{ fontVariantNumeric: "tabular-nums" }}>
                    <THead>
                      <TR>
                        <TH>FHIR R4 resource type</TH>
                        <TH>Source tag</TH>
                      </TR>
                    </THead>
                    <TBody>
                      {resources.map((r) => (
                        <TR key={r.resourceId}>
                          <TD>{r.resourceType}</TD>
                          <TD>
                            <Tag>{r.source}</Tag>
                          </TD>
                        </TR>
                      ))}
                    </TBody>
                  </Table>
                )}
                <div className="my-4">
                  <Rule />
                </div>
                {confirming ? (
                  <div className="dc-in">
                    <p className="text-sm">
                      Remove {selected.personaId || selected.id} and all its records? It leaves the
                      worklist and the timeline straight away.
                    </p>
                    <div className="mt-4 flex flex-wrap gap-3">
                      <Button
                        className={focus}
                        style={primaryBtn}
                        disabled={deleting}
                        onClick={() => removePatient(selected)}
                      >
                        {deleting ? "Removing..." : "Remove patient and records"}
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
          {patientsState === "loading" && <p className="mt-4 text-sm">Loading patients...</p>}
          {patientsState === "error" && (
            <p className="mt-4 text-sm">The patient list did not load.</p>
          )}
          {patientsState === "ready" && patients.length === 0 && (
            <div className="mt-4">
              <Empty
                title="No patients to replay"
                description="Ingest a persona on the Ingest tab, then come back to replay its odyssey."
              />
            </div>
          )}
          {patientsState === "ready" && patients.length > 0 && (
            <>
              <div className="mt-4 max-w-sm">
                <Label htmlFor="replay-persona">Persona</Label>
                <Select
                  id="replay-persona"
                  className="mt-2 rounded-none"
                  value={replayPatientId}
                  onChange={(e) => setReplayPatientId(e.target.value)}
                  style={{ outlineColor: brand.primaryColor }}
                >
                  {patients.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.personaId || p.id}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="mt-6">
                {replayState === "loading" && (
                  <p className="text-sm">Loading the odyssey replay...</p>
                )}
                {replayState === "error" && (
                  <p className="text-sm">The odyssey replay did not load.</p>
                )}
                {replayState === "ready" && replay && (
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
                      {replay.leadTime}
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
                          {replay.whatHappened.map((step, i) => (
                            <li
                              key={i}
                              style={{
                                borderLeft: "1px solid " + brand.neutralColor,
                                paddingLeft: "12px",
                              }}
                            >
                              {step.description}
                            </li>
                          ))}
                        </ol>
                      </div>
                      <div>
                        <Head as="h3" className="text-sm font-semibold">
                          With the copilot
                        </Head>
                        <ol className="mt-3 space-y-3 text-sm leading-relaxed">
                          {replay.withCopilot.map((step, i) => (
                            <li
                              key={i}
                              style={{
                                borderLeft: "1px solid " + brand.accentColor,
                                paddingLeft: "12px",
                              }}
                            >
                              {step.description}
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
                      {replay.connectedFacts.map((f, i) => (
                        <li key={i} className="flex gap-2">
                          <span
                            className="mt-2 h-1.5 w-1.5 shrink-0 rotate-45"
                            style={{ backgroundColor: brand.accentColor }}
                            aria-hidden="true"
                          />
                          {f.description} — {f.provider}
                        </li>
                      ))}
                    </ul>
                  </Frame>
                )}
              </div>
            </>
          )}

          <div className="mt-10">
            <Head as="h2" className="text-lg font-semibold">
              Cohort metrics
            </Head>
            <p className="mt-2 text-sm" style={{ color: brand.neutralColor }}>
              Lead-time and flag-traceability metrics computed over the scored labeled cohort.
            </p>
          </div>
          {metricsState === "loading" && (
            <div
              className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
              style={{ fontVariantNumeric: "tabular-nums" }}
            >
              {[0, 1, 2].map((i) => (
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
              ))}
            </div>
          )}
          {metricsState === "error" && (
            <Frame className="dc-in mt-5 p-4">
              <p className="flex items-center gap-2 text-sm">
                <AlertCircle size={16} aria-hidden="true" />
                Cohort metrics did not load.
              </p>
            </Frame>
          )}
          {metricsState === "ready" && metrics && (
            <div
              className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
              style={{ fontVariantNumeric: "tabular-nums" }}
            >
              {[
                {
                  label: "Cohort patients scored",
                  value: String(metrics.leadTime.cohortSize),
                  hint: "labelled set",
                },
                {
                  label: "Average lead time",
                  value: metrics.leadTime.averageLeadTimeDays + " days",
                  hint: "flag to historical diagnosis",
                },
                {
                  label: "Median lead time",
                  value: metrics.leadTime.medianLeadTimeDays + " days",
                  hint: "flag to historical diagnosis",
                },
                {
                  label: "Flags raised",
                  value: String(metrics.flagTraceability.flaggedCount),
                  hint: "over the cohort",
                },
                {
                  label: "Flags traced to source",
                  value: String(metrics.flagTraceability.traceableFlagCount),
                  hint: "every flag linked to a record",
                },
                {
                  label: "Traceable flag rate",
                  value: Math.round(metrics.flagTraceability.traceableFlagRate * 100) + "%",
                  hint: "of flags raised",
                },
              ].map((m) => (
                <Frame key={m.label} className="p-4">
                  <Stat label={m.label} value={m.value} hint={m.hint} />
                </Frame>
              ))}
            </div>
          )}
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
