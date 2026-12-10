// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import { useParams } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataTable, DataForm, DataList } from "@/blocks";
import { api } from "@/api/client";

const { Button, Badge, Tabs, Stat, Empty } = UI;

const {
  Check,
  X,
  ChevronRight,
  ChevronDown,
  ChevronLeft,
  Bell,
  FileText,
  Clock,
  Edit,
  Filter,
  ArrowLeft,
  AlertCircle,
  CheckCircle,
} = Icons;

const SURFACE = "rgba(255,255,255,0.62)";
const SURFACE_2 = "rgba(255,255,255,0.4)";
const MUTED = "rgba(18,32,28,0.72)";
const HEAD = { fontFamily: brand.fontHeading, textTransform: "uppercase", letterSpacing: "0.16em" };

const CASES = [
  {
    id: "hero-01",
    name: "Marcus Bell",
    meta: "42 years, male. Back pain since 2018. PCP: Dr. A. Reyes, Fairview Medicine.",
    tier: "High",
    score: "0.87",
    reach: "8 of 11 years",
    reachHint: "4 providers, 1 payer",
    reason:
      "Inflammatory back pain with a positive HLA-B27 and sacroiliac oedema, never connected across four providers.",
    scored: "10 Dec 2026, 08:12",
    stale: "Timeline updated 09:40 today",
    shared: "Opened from the patient's share link, sent 8 Dec 2026, 14:02.",
    lead: "Flagged High on 14 Mar 2021, two years four months before the simulated diagnosis date of 19 Jul 2023.",
    alt: null,
    need: null,
    evidence: [
      {
        id: "e1",
        dir: "for",
        top: true,
        text: "HLA-B27 positive",
        res: {
          id: "obs-4411",
          type: "Observation",
          date: "14 Mar 2021",
          origin: "Record",
          snippet: "HLA-B27 antigen: DETECTED. Fairview Medicine, ordered by Dr. A. Reyes.",
        },
      },
      {
        id: "e2",
        dir: "for",
        top: true,
        text: "MRI lumbar spine notes bone marrow oedema at both sacroiliac joints",
        res: {
          id: "rep-2210",
          type: "DiagnosticReport",
          date: "02 Sep 2024",
          origin: "Record",
          snippet:
            "Subchondral bone marrow oedema involving both sacroiliac joints, iliac and sacral sides. Correlate clinically.",
        },
      },
      {
        id: "e3",
        dir: "for",
        top: true,
        text: "Stiffness on waking over 60 minutes, five mornings a week",
        res: {
          id: "intake-stiffness",
          type: "Intake response",
          date: "06 Dec 2026",
          origin: "You told us",
          snippet: "Stiffness when I wake lasts more than an hour and eases once I move around.",
        },
      },
      {
        id: "e4",
        dir: "for",
        text: "Pain settles within 48 hours on naproxen 500 mg twice daily",
        res: {
          id: "med-1180",
          type: "MedicationRequest",
          date: "11 Nov 2022",
          origin: "Record",
          snippet: "Naproxen 500 mg BD, 30 days. Follow-up note: good relief within two days.",
        },
      },
      {
        id: "e5",
        dir: "for",
        text: "Nine physiotherapy visits billed in 14 months with no spine imaging ordered",
        res: {
          id: "clm-7731",
          type: "Claim",
          date: "Feb 2022 to Apr 2023",
          origin: "Insurance claim",
          snippet: "CPT 97110, nine units across 14 months, Meridian Health Plan.",
        },
      },
      {
        id: "e6",
        dir: "against",
        text: "A 2019 note records pain worsening after heavy lifting, which fits mechanical strain",
        conflict: "Chronic lumbar strain",
        conflictNote:
          "Strain does not explain the night pain, the HLA-B27 result or the sacroiliac oedema that followed.",
        res: {
          id: "doc-0912",
          type: "DocumentReference",
          date: "22 Jun 2019",
          origin: "Record",
          snippet:
            "Pain worse after moving boxes at work. Impression: chronic lumbar strain. Advised rest and ibuprofen.",
        },
      },
      {
        id: "e7",
        dir: "against",
        text: "No peripheral arthritis, dactylitis or enthesitis recorded at any visit",
        res: {
          id: "enc-3380",
          type: "Encounter",
          date: "18 Jan 2026",
          origin: "Record",
          snippet: "Musculoskeletal: no joint swelling. Heel and Achilles non-tender.",
        },
      },
    ],
    criteria: [
      [
        "Inflammatory back pain",
        "Met",
        "Night pain in the second half of the night, eases on moving.",
      ],
      ["Age at onset under 45", "Met", "First recorded back pain at age 34."],
      ["HLA-B27 positive", "Met", "Observation obs-4411, 14 Mar 2021."],
      ["Sacroiliitis on imaging", "Met", "Bilateral oedema on MRI, 02 Sep 2024."],
      ["Good response to NSAIDs", "Met", "Relief within 48 hours on naproxen."],
      ["Elevated CRP", "Missing", "No CRP in the reachable record since 2019."],
      ["Uveitis", "Missing", "No ophthalmology encounter or claim found."],
      ["Family history of SpA", "Missing", "Question not answered at intake."],
    ],
    workup: [
      {
        id: "w1",
        title: "CRP",
        subtitle:
          "No inflammatory marker since 2019. A current value either supports or weakens the flag.",
      },
      {
        id: "w2",
        title: "ESR",
        subtitle: "Read alongside CRP; a normal pair does not rule axSpA out on its own.",
      },
      {
        id: "w3",
        title: "HLA-B27",
        subtitle:
          "Already positive on 14 Mar 2021. Carry the result into the referral rather than repeating it.",
      },
      {
        id: "w4",
        title: "SI-joint MRI",
        subtitle:
          "The 2024 lumbar study was not a dedicated SI protocol. A targeted study grades the oedema.",
      },
      {
        id: "w5",
        title: "Rheumatology referral",
        subtitle:
          "Four met criteria plus imaging oedema. Rheumatology decides on treatment, not this tool.",
      },
    ],
  },
  {
    id: "hero-03",
    name: "Dana Whitfield",
    meta: "37 years, female. Two pregnancies. PCP: Dr. M. Okafor, Linden Family Health.",
    tier: "Moderate",
    score: "0.41",
    reach: "6 of 9 years",
    reachHint: "2 providers, 1 payer",
    reason:
      "Looks like it, is not. Pelvic sclerosis is triangular and iliac-sided, which reads better as osteitis condensans ilii.",
    scored: "09 Dec 2026, 16:48",
    stale: null,
    shared: null,
    lead: null,
    alt: "Osteitis condensans ilii",
    need: null,
    evidence: [
      {
        id: "f1",
        dir: "for",
        top: true,
        text: "Low back and buttock pain for three years, worse after standing",
        res: {
          id: "intake-pattern",
          type: "Intake response",
          date: "05 Dec 2026",
          origin: "You told us",
          snippet: "Aches across the back of the pelvis after a long shift on my feet.",
        },
      },
      {
        id: "f2",
        dir: "for",
        top: true,
        text: "Pelvic X-ray reports sclerosis adjacent to both sacroiliac joints",
        res: {
          id: "rep-5512",
          type: "DiagnosticReport",
          date: "17 May 2025",
          origin: "Record",
          snippet:
            "Triangular sclerosis adjacent to the inferior sacroiliac joints, iliac side, joint spaces preserved, no erosion.",
        },
      },
      {
        id: "f3",
        dir: "for",
        text: "Two chiropractic claim runs in 2024 and 2025",
        res: {
          id: "clm-9043",
          type: "Claim",
          date: "2024 to 2025",
          origin: "Insurance claim",
          snippet: "CPT 98940, 16 units, Beacon Mutual.",
        },
      },
      {
        id: "f4",
        dir: "against",
        top: true,
        text: "Sclerosis is triangular, iliac-sided and without erosion, the hallmark of a look-alike",
        conflict: "Osteitis condensans ilii",
        conflictNote:
          "The named alternative explains the imaging and the post-partum timing. It does not explain night pain, and none is reported.",
        res: {
          id: "rep-5512",
          type: "DiagnosticReport",
          date: "17 May 2025",
          origin: "Record",
          snippet:
            "Joint spaces preserved, no erosion or ankylosis. Appearances favour osteitis condensans ilii.",
        },
      },
      {
        id: "f5",
        dir: "against",
        text: "HLA-B27 negative",
        res: {
          id: "obs-6620",
          type: "Observation",
          date: "03 Jun 2025",
          origin: "Record",
          snippet: "HLA-B27 antigen: NOT DETECTED.",
        },
      },
      {
        id: "f6",
        dir: "against",
        text: "No night pain and no clear NSAID response at intake",
        res: {
          id: "intake-night",
          type: "Intake response",
          date: "05 Dec 2026",
          origin: "You told us",
          snippet: "I sleep through. Ibuprofen helps about as much as a hot shower.",
        },
      },
    ],
    criteria: [
      ["Inflammatory back pain", "Missing", "No night pain, no morning stiffness over 30 minutes."],
      ["Age at onset under 45", "Met", "Onset recorded at age 34."],
      ["HLA-B27 positive", "Missing", "Negative on 03 Jun 2025."],
      [
        "Sacroiliitis on imaging",
        "Missing",
        "Sclerosis without erosion or oedema does not meet the definition.",
      ],
      ["Good response to NSAIDs", "Missing", "No clear response reported."],
      ["Family history of SpA", "Missing", "None reported at intake."],
    ],
    workup: [
      {
        id: "x1",
        title: "CRP",
        subtitle: "A normal value supports the look-alike reading and closes the question faster.",
      },
      {
        id: "x2",
        title: "SI-joint MRI",
        subtitle:
          "Only if night pain appears. Oedema would move this case; sclerosis alone will not.",
      },
      {
        id: "x3",
        title: "Pelvic floor and gait review",
        subtitle: "Fits the post-partum pattern named as the alternative.",
      },
    ],
  },
  {
    id: "hero-05",
    name: "Owen Marsh",
    meta: "29 years, male. New to the panel. Prior insurer not reachable.",
    tier: "Insufficient history",
    score: "Not scored",
    reach: "7 months",
    reachHint: "1 provider, 1 payer",
    reason:
      "Seven months of claims and an unfinished intake. Not enough to flag, and not enough to reassure. This is not a Low.",
    scored: "10 Dec 2026, 07:05",
    stale: null,
    shared: null,
    lead: null,
    alt: null,
    need: [
      "Symptom intake answers. Two of nine questions are answered, stiffness and night pain are both blank.",
      "Any sacroiliac or lumbar imaging report. None is reachable.",
      "HLA-B27. Never ordered by the current provider.",
      "Claims before Jun 2026 from the prior payer, Meridian Health Plan.",
    ],
    evidence: [
      {
        id: "g1",
        dir: "for",
        top: true,
        text: "Two urgent care visits for low back pain in seven months",
        res: {
          id: "enc-7701",
          type: "Encounter",
          date: "14 Aug 2026",
          origin: "Record",
          snippet: "Low back pain, no red flags. Advised NSAIDs and review if persisting.",
        },
      },
    ],
    criteria: [
      ["Inflammatory back pain", "Missing", "Intake incomplete, questions unanswered."],
      ["Age at onset under 45", "Met", "First recorded episode at age 29."],
      ["HLA-B27 positive", "Missing", "Not assessed, no result reachable."],
      ["Sacroiliitis on imaging", "Missing", "Not assessed, no imaging reachable."],
      ["Good response to NSAIDs", "Missing", "Not assessed, intake question unanswered."],
    ],
    workup: [],
  },
];

// AC-058: the only decision values the API accepts, mapped to and from the
// on-screen labels the decision form shows and submits.
const DECISION_LABELS = {
  agree: "Agree",
  disagree: "Disagree",
  need_more_info: "Need more info",
};
const DECISION_VALUES = {
  Agree: "agree",
  Disagree: "disagree",
  "Need more info": "need_more_info",
};

const DEC_FIELDS = [
  {
    key: "decision",
    label: "Your decision",
    type: "select",
    required: true,
    options: ["Agree", "Disagree", "Need more info"],
  },
  {
    key: "reason",
    label: "Reason",
    type: "textarea",
    required: true,
    placeholder: "What made you agree, disagree or hold?",
  },
];
const OUT_FIELDS = [
  {
    key: "hla_b27",
    label: "HLA-B27",
    type: "select",
    required: true,
    options: ["Negative", "Positive", "Not done"],
  },
  {
    key: "crp",
    label: "CRP",
    type: "select",
    required: true,
    options: ["Negative, within range", "Raised", "Not done"],
  },
  {
    key: "mri",
    label: "SI-joint MRI",
    type: "select",
    required: true,
    options: ["Negative", "Sacroiliitis seen", "Not done"],
  },
  {
    key: "details",
    label: "Notes for the record",
    type: "textarea",
    placeholder: "Dates, ordering clinician, anything the engine should keep.",
  },
];

const Frame = ({ children, className, pad }) => (
  <div className={className} style={{ border: "1px solid " + brand.primaryColor, padding: "3px" }}>
    <div
      className={pad || "p-6"}
      style={{ border: "1px solid " + brand.accentColor, backgroundColor: SURFACE, height: "100%" }}
    >
      {children}
    </div>
  </div>
);

const Rule = ({ className }) => (
  <div className={"flex items-center gap-3 " + (className || "")} aria-hidden="true">
    <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
    <span className="h-2 w-2 rotate-45" style={{ backgroundColor: brand.accentColor }} />
    <span className="h-px flex-1" style={{ backgroundColor: brand.accentColor }} />
  </div>
);

export default function Screen() {
  const navigate = useNavigate();
  const { token } = useParams();
  const [idx, setIdx] = React.useState(0);
  const [tab, setTab] = React.useState("evidence");
  const [open, setOpen] = React.useState(null);
  const [decisionState, setDecisionState] = React.useState({ status: "loading", data: null });
  const [decisionError, setDecisionError] = React.useState("");
  const [editing, setEditing] = React.useState(false);
  const [outcomes, setOutcomes] = React.useState({});
  const [outcomeOpen, setOutcomeOpen] = React.useState(false);
  const [pending, setPending] = React.useState(null);
  const [outcomeSubmitting, setOutcomeSubmitting] = React.useState(false);
  const [outcomeError, setOutcomeError] = React.useState("");
  const [scoring, setScoring] = React.useState("idle");
  const [fresh, setFresh] = React.useState(false);
  const [resourceDetail, setResourceDetail] = React.useState(null);
  const [summary, setSummary] = React.useState({ status: "loading", data: null });
  const [shareState, setShareState] = React.useState("idle");
  const [shareData, setShareData] = React.useState(null);
  const [shareError, setShareError] = React.useState("");
  const [scoreResult, setScoreResult] = React.useState({ status: "loading", data: null });
  const timer = React.useRef(null);

  // AC-031: once a shared token has resolved, the persona it names is what this screen
  // shows, in place of the worklist's current case, until a different token is opened.
  const c = token
    ? (summary.status === "ready" && CASES.find((item) => item.id === summary.data.personaId)) ||
      CASES[0]
    : CASES[idx];
  const outcome = outcomes[c.id];
  // AC-043: whether the tier was actually lowered comes from the workup-outcome
  // endpoint's own answer, not a client-side guess at the backend's rule.
  const ruledOut = Boolean(outcome && outcome.tierLowered);
  const scoredTier = summary.status === "ready" ? summary.data.tier : null;
  const tier = ruledOut ? "Low" : scoredTier || c.tier;
  // AC-059: the previously recorded decision and reason are shown on reopen, mapped
  // from the API's agree/disagree/need_more_info value to its on-screen label.
  const decisionData = decisionState.status === "ready" ? decisionState.data : null;
  const decision =
    decisionData && decisionData.decision
      ? {
          decision: DECISION_LABELS[decisionData.decision] || decisionData.decision,
          reason: decisionData.reason,
          when: decisionData.createdAt,
        }
      : null;

  React.useEffect(() => () => clearTimeout(timer.current), []);
  React.useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      if (pending) setPending(null);
      else if (open) setOpen(null);
      else if (outcomeOpen) setOutcomeOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [pending, open, outcomeOpen]);

  // AC-022: opening an evidence item fetches the underlying source record it was derived
  // from, straight from the resource endpoint, rather than trusting a cached description.
  React.useEffect(() => {
    if (!open) {
      setResourceDetail(null);
      return undefined;
    }
    const ev = [...evFor, ...evAgainst, ...conflictItems, ...c.evidence].find(
      (item) => item.id === open,
    );
    if (!ev) return undefined;
    let cancelled = false;
    setResourceDetail({ status: "loading" });
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/resources/{resource_id}", {
        params: { path: { patient_id: c.id, resource_id: ev.res.id } },
      });
      if (cancelled) return;
      setResourceDetail(error || !data ? { status: "error" } : { status: "ready", data });
    })();
    return () => {
      cancelled = true;
    };
  }, [open, c.id]);

  // AC-033, AC-035: the tier and the ASAS/SPARTAN criteria shown come from the
  // rules-plus-model engine's own result, fetched fresh for the current patient.
  React.useEffect(() => {
    if (token) return undefined;
    let cancelled = false;
    setSummary({ status: "loading", data: null });
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/case-summary", {
        params: { path: { patient_id: c.id } },
      });
      if (cancelled) return;
      setSummary(error || !data ? { status: "error", data: null } : { status: "ready", data });
    })();
    return () => {
      cancelled = true;
    };
  }, [c.id, token]);

  // AC-031: a shared link or QR code resolves to the persona's case summary once the
  // clinician opening it is authenticated.
  React.useEffect(() => {
    if (!token) return undefined;
    let cancelled = false;
    setSummary({ status: "loading", data: null });
    (async () => {
      const { data, error } = await api.GET("/shared/{token}", { params: { path: { token } } });
      if (cancelled) return;
      setSummary(error || !data ? { status: "error", data: null } : { status: "ready", data });
    })();
    return () => {
      cancelled = true;
    };
  }, [token]);

  // AC-030: the share link and QR code come from the share endpoint, not a client-side
  // guess at the token or the image it encodes.
  const createShare = async () => {
    setShareState("busy");
    setShareError("");
    const { data, error } = await api.POST("/patients/{patient_id}/share", {
      params: { path: { patient_id: c.id } },
      body: { inviteToken: c.id },
    });
    if (error || !data) {
      setShareError((error && error.detail) || "Could not create the share link. Try again.");
      setShareState("error");
      return;
    }
    setShareData(data);
    setShareState("ready");
  };

  // AC-036, AC-037, AC-038: evidence for and against the flag, any conflicting label on
  // the record, and the source_id that links each item to its source record, come from
  // the scoring pipeline's own result for this patient.
  React.useEffect(() => {
    let cancelled = false;
    setScoreResult({ status: "loading", data: null });
    (async () => {
      const outcome = await api.POST("/patients/{patient_id}/score", {
        params: { path: { patient_id: c.id } },
      });
      if (cancelled) return;
      const data = outcome && outcome.data;
      const error = outcome && outcome.error;
      setScoreResult(error || !data ? { status: "error", data: null } : { status: "ready", data });
    })();
    return () => {
      cancelled = true;
    };
  }, [c.id]);

  // AC-059: reopening a case reads back any decision and reason previously recorded
  // against it, so an earlier agree/disagree/need-more-info choice is shown again.
  React.useEffect(() => {
    let cancelled = false;
    setDecisionState({ status: "loading", data: null });
    (async () => {
      const { data, error } = await api.GET("/patients/{patient_id}/decision", {
        params: { path: { patient_id: c.id } },
      });
      if (cancelled) return;
      setDecisionState(
        error || !data ? { status: "error", data: null } : { status: "ready", data },
      );
    })();
    return () => {
      cancelled = true;
    };
  }, [c.id]);

  // AC-058: records the clinician's decision and reason against the case.
  const submitDecision = async (v) => {
    setDecisionError("");
    const { data, error } = await api.POST("/patients/{patient_id}/decision", {
      params: { path: { patient_id: c.id } },
      body: { decision: DECISION_VALUES[v.decision] || v.decision, reason: v.reason },
    });
    if (error || !data) {
      setDecisionError((error && error.detail) || "Could not record the decision. Try again.");
      return;
    }
    setDecisionState({ status: "ready", data });
    setEditing(false);
  };

  const go = (d) => {
    clearTimeout(timer.current);
    setIdx((idx + d + CASES.length) % CASES.length);
    setTab("evidence");
    setOpen(null);
    setEditing(false);
    setOutcomeOpen(false);
    setPending(null);
    setOutcomeError("");
    setDecisionError("");
    setScoring("idle");
    setFresh(false);
  };

  const rescore = () => {
    setScoring("busy");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      if (c.need) setScoring("error");
      else {
        setScoring("idle");
        setFresh(true);
      }
    }, 1100);
  };

  const tierBox = {
    backgroundColor: tier === "High" ? brand.primaryColor : "transparent",
    color: tier === "High" ? brand.accentColor : brand.primaryColor,
    border: "1px solid " + brand.primaryColor,
    fontFamily: brand.fontHeading,
    letterSpacing: "0.22em",
  };
  const TierIcon =
    tier === "High" ? AlertCircle : tier === "Insufficient history" ? Clock : CheckCircle;

  // AC-036, AC-038: once the scoring pipeline has answered for this patient, the for and
  // against lists it returned replace the illustrative ones, each item keeping the
  // source_id that links it to its source record.
  const liveScore = scoreResult.status === "ready" ? scoreResult.data : null;
  const liveEvidenceFor =
    liveScore && Array.isArray(liveScore.evidenceFor) ? liveScore.evidenceFor : null;
  const liveEvidenceAgainst =
    liveScore && Array.isArray(liveScore.evidenceAgainst) ? liveScore.evidenceAgainst : null;

  const evFor = liveEvidenceFor
    ? liveEvidenceFor.map((item, i) => ({
        id: "ev-for-" + i,
        text: item.description,
        res: { id: item.sourceId || null, type: null, date: null, origin: null },
      }))
    : c.evidence.filter((e) => e.dir === "for");
  const evAgainst = liveEvidenceAgainst
    ? liveEvidenceAgainst.map((item, i) => ({
        id: "ev-against-" + i,
        text: item.description,
        res: { id: item.sourceId || null, type: null, date: null, origin: null },
      }))
    : c.evidence.filter((e) => e.dir === "against");

  // AC-037: a conflicting label the scoring pipeline found on the record, named
  // alongside why it may not fully explain the findings, linked to its source record.
  const conflictingLabels =
    liveScore && Array.isArray(liveScore.conflictingLabels) ? liveScore.conflictingLabels : [];
  const conflictItems = conflictingLabels.map((cl, i) => ({
    id: "conflict-" + i,
    text: cl.label,
    conflict: cl.label,
    conflictNote: cl.explanation,
    res: { id: cl.sourceId || null, type: null, date: null, origin: null },
  }));

  // Stable across renders that don't touch open/resourceDetail/c: an inline component
  // recreated on every render would unmount and remount its buttons whenever unrelated
  // state (such as the case-summary fetch below) settles, dropping an in-flight click.
  const EvidenceList = React.useCallback(
    ({ items }) => (
      <ul className="divide-y" style={{ borderColor: "rgba(18,32,28,0.12)" }}>
        {items.map((e) => (
          <li key={e.id} className="py-3">
            <button
              type="button"
              className="ds-f flex w-full items-start gap-3 text-left"
              aria-expanded={open === e.id}
              onClick={() => setOpen(open === e.id ? null : e.id)}
            >
              <span
                className="mt-1 h-2 w-2 shrink-0 rotate-45"
                style={{ backgroundColor: brand.accentColor }}
                aria-hidden="true"
              />
              <span className="flex-1">
                <span className="block text-[15px] leading-6">{e.text}</span>
                <span
                  className="mt-1 block text-[13px]"
                  style={{ color: MUTED, fontVariantNumeric: "tabular-nums" }}
                >
                  {e.res.type ? (
                    <>
                      {e.res.type} {e.res.id}, {e.res.date}, source: {e.res.origin}
                    </>
                  ) : (
                    <>Source record: {e.res.id || "not linked"}</>
                  )}
                </span>
                {e.conflict ? (
                  <span
                    className="mt-2 block px-3 py-2 text-[13px] leading-5"
                    style={{ border: "1px solid " + brand.accentColor, color: brand.primaryColor }}
                  >
                    Conflicting label on file: <strong>{e.conflict}</strong>. {e.conflictNote}
                  </span>
                ) : null}
              </span>
              <ChevronDown
                size={16}
                aria-hidden="true"
                className="mt-1 shrink-0 transition-transform duration-150"
                style={{ transform: open === e.id ? "rotate(180deg)" : "none" }}
              />
            </button>
            {open === e.id ? (
              <div
                className="ds-in mt-3 ml-5 p-4"
                style={{ border: "1px solid " + brand.accentColor, backgroundColor: SURFACE_2 }}
              >
                <h4 className="text-[11px]" style={HEAD}>
                  Source record
                </h4>
                {!resourceDetail || resourceDetail.status === "loading" ? (
                  <p
                    className="mt-2 text-[14px] leading-6"
                    style={{ color: MUTED }}
                    aria-live="polite"
                  >
                    Loading the source record…
                  </p>
                ) : resourceDetail.status === "error" ? (
                  <p className="mt-2 text-[14px] leading-6" style={{ color: MUTED }} role="alert">
                    Could not load the source record. Try again.
                  </p>
                ) : (
                  <>
                    <p className="mt-2 text-[14px] leading-6">“{e.res.snippet}”</p>
                    <dl
                      className="mt-3 grid grid-cols-3 gap-y-1 text-[13px]"
                      style={{ fontVariantNumeric: "tabular-nums" }}
                    >
                      <dt style={{ color: MUTED }}>Resource</dt>
                      <dd className="col-span-2">
                        {resourceDetail.data.resourceType}, {resourceDetail.data.id}
                      </dd>
                      <dt style={{ color: MUTED }}>Date</dt>
                      <dd className="col-span-2">{e.res.date || resourceDetail.data.createdAt}</dd>
                      <dt style={{ color: MUTED }}>Source origin</dt>
                      <dd className="col-span-2">{resourceDetail.data.source}</dd>
                    </dl>
                  </>
                )}
                <Button
                  className="mt-4"
                  variant="secondary"
                  onClick={() =>
                    navigate("health-story", {
                      state: { personaId: c.id, label: c.name, patientId: c.id },
                    })
                  }
                >
                  <FileText size={14} aria-hidden="true" /> Open in the timeline
                </Button>
              </div>
            ) : null}
          </li>
        ))}
      </ul>
    ),
    // navigate is a fresh wrapper each render (useNavigate, lib/navigate.ts) but always
    // calls the same underlying router navigate, so it is safe to leave out here: including
    // it would invalidate this memo, and the remount that follows, on every render.
    [open, resourceDetail, c],
  );

  return (
    <div
      className="mx-auto max-w-5xl px-6 py-8"
      style={{ fontFamily: brand.fontBody, color: brand.primaryColor }}
    >
      <style>{`@keyframes dsIn{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
.ds-in{animation:dsIn .18s ease-out}
.ds-f:focus-visible{outline:2px solid ${brand.primaryColor};outline-offset:2px}
@media (prefers-reduced-motion:reduce){.ds-in{animation:none}}`}</style>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <Button variant="ghost" onClick={() => navigate("worklist")}>
          <ArrowLeft size={14} aria-hidden="true" /> Back to the worklist
        </Button>
        <div className="flex items-center gap-2" style={{ fontVariantNumeric: "tabular-nums" }}>
          <Button variant="ghost" aria-label="Previous case in the worklist" onClick={() => go(-1)}>
            <ChevronLeft size={16} aria-hidden="true" />
          </Button>
          <span className="text-[13px]" style={{ color: MUTED }}>
            Case {idx + 1} of {CASES.length}
          </span>
          <Button variant="ghost" aria-label="Next case in the worklist" onClick={() => go(1)}>
            <ChevronRight size={16} aria-hidden="true" />
          </Button>
        </div>
      </div>

      <header className="mt-6 text-center">
        <h1 className="text-[22px]" style={HEAD}>
          Case summary
        </h1>
        <p
          className="mt-3 text-[17px]"
          style={{ fontFamily: brand.fontHeading, letterSpacing: "0.08em" }}
        >
          {c.name}, {c.id}
        </p>
        <p className="mt-1 text-[14px]" style={{ color: MUTED }}>
          {c.meta}
        </p>
      </header>

      {c.shared ? (
        <p
          className="mt-4 px-4 py-2 text-center text-[13px]"
          style={{ border: "1px solid " + brand.accentColor, color: brand.primaryColor }}
        >
          {c.shared}
        </p>
      ) : null}

      <Rule className="my-6" />

      <Frame pad="p-8">
        {scoring === "busy" ? (
          <div className="animate-pulse space-y-4 text-center" aria-live="polite">
            <p className="text-[11px]" style={{ ...HEAD, color: MUTED }}>
              Rescoring from the latest timeline
            </p>
            <div className="mx-auto h-12 w-64" style={{ backgroundColor: "rgba(18,32,28,0.10)" }} />
            <div className="mx-auto h-4 w-3/4" style={{ backgroundColor: "rgba(18,32,28,0.10)" }} />
            <div className="mx-auto h-4 w-1/2" style={{ backgroundColor: "rgba(18,32,28,0.10)" }} />
          </div>
        ) : scoring === "error" ? (
          <div className="text-center">
            <h2 className="flex items-center justify-center gap-2 text-[13px]" style={HEAD}>
              <AlertCircle size={16} aria-hidden="true" /> Scoring stopped
            </h2>
            <p className="mx-auto mt-3 max-w-xl text-[15px] leading-6">
              The engine needs intake answers before it can rescore {c.id}. Two of nine questions
              are answered, so the rules run out of input at the stiffness question. The earlier
              result is still shown below.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-3">
              <Button onClick={rescore}>Try the rescore again</Button>
              <Button variant="secondary" onClick={() => navigate("intake")}>
                Open the symptom intake
              </Button>
            </div>
          </div>
        ) : (
          <div className="text-center">
            <p className="text-[11px]" style={{ ...HEAD, color: MUTED }}>
              Risk tier
            </p>
            {summary.status === "loading" ? (
              <p className="mt-3 text-[14px]" style={{ color: MUTED }} aria-live="polite">
                Loading the risk tier…
              </p>
            ) : summary.status === "error" ? (
              <p className="mt-3 text-[14px]" style={{ color: MUTED }} role="alert">
                Could not load the risk tier. Try again.
              </p>
            ) : (
              <p
                className="mt-3 inline-flex items-center gap-3 px-6 py-3 text-[28px]"
                style={tierBox}
              >
                <TierIcon size={20} aria-hidden="true" /> {tier}
              </p>
            )}
            {ruledOut ? (
              <p className="mx-auto mt-3 max-w-xl text-[13px]" style={{ color: MUTED }}>
                Lowered from {c.tier} after a negative workup was recorded.
              </p>
            ) : null}
            <p className="mx-auto mt-5 max-w-2xl text-[17px] leading-7">{c.reason}</p>
            {c.alt ? (
              <p
                className="mx-auto mt-4 max-w-xl px-4 py-2 text-[14px]"
                style={{ border: "1px solid " + brand.accentColor }}
              >
                Named alternative: <strong>{c.alt}</strong>
              </p>
            ) : null}
            {c.lead ? (
              <p
                className="mx-auto mt-4 flex max-w-xl items-center justify-center gap-2 text-[13px]"
                style={{ color: MUTED, fontVariantNumeric: "tabular-nums" }}
              >
                <Clock size={14} aria-hidden="true" /> {c.lead}
              </p>
            ) : null}

            <div
              className="mx-auto mt-6 grid max-w-md grid-cols-2 gap-6 text-left"
              style={{ fontVariantNumeric: "tabular-nums" }}
            >
              <Stat label="Model score" value={c.score} hint="Rules plus static model artifact" />
              <Stat label="History reachable" value={c.reach} hint={c.reachHint} />
            </div>

            {c.need ? (
              <div
                className="mx-auto mt-6 max-w-2xl p-5 text-left"
                style={{ border: "1px solid " + brand.accentColor }}
              >
                <h2 className="text-[12px]" style={HEAD}>
                  What we need
                </h2>
                <ul className="mt-3 space-y-2 text-[14px] leading-6">
                  {c.need.map((n) => (
                    <li key={n} className="flex gap-3">
                      <span
                        className="mt-2 h-1.5 w-1.5 shrink-0 rotate-45"
                        style={{ backgroundColor: brand.accentColor }}
                        aria-hidden="true"
                      />
                      <span>{n}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}

            <Rule className="my-7" />
            <h2 className="text-[12px]" style={HEAD}>
              Top evidence
            </h2>
            <div className="mx-auto mt-2 max-w-2xl text-left">
              <EvidenceList items={c.evidence.filter((e) => e.top)} />
            </div>

            <p
              className="mt-6 text-[13px]"
              style={{ color: MUTED, fontVariantNumeric: "tabular-nums" }}
            >
              {fresh ? "Scored just now" : "Scored " + c.scored}
              {c.stale && !fresh ? ". " + c.stale : ""}
            </p>
            <Button className="mt-3" variant="secondary" onClick={rescore}>
              Rescore from the latest timeline
            </Button>
          </div>
        )}
      </Frame>

      <Rule className="my-7" />

      <Tabs
        tabs={[
          { key: "evidence", label: "Evidence" },
          { key: "criteria", label: "ASAS / SPARTAN" },
          { key: "workup", label: "Suggested workup" },
          { key: "decision", label: "Decision and outcome" },
          { key: "share", label: "Share" },
        ]}
        active={tab}
        onChange={(k) => {
          setTab(k);
          setOpen(null);
        }}
      />

      <div className="mt-6">
        {tab === "evidence" ? (
          <div className="grid gap-6 md:grid-cols-2">
            <Frame>
              <h2 className="text-[12px]" style={HEAD}>
                Evidence for the flag
              </h2>
              <div className="mt-2">
                <EvidenceList items={evFor} />
              </div>
            </Frame>
            <Frame>
              <h2 className="text-[12px]" style={HEAD}>
                Evidence against
              </h2>
              {evAgainst.length ? (
                <div className="mt-2">
                  <EvidenceList items={evAgainst} />
                </div>
              ) : (
                <div className="mt-4">
                  <Empty
                    title="No counter-evidence yet"
                    description="There is too little reachable history to weigh against the flag. The What we need list above is the fastest way to change that."
                  />
                </div>
              )}
            </Frame>
          </div>
        ) : null}

        {tab === "evidence" && conflictItems.length ? (
          <Frame className="mt-6">
            <h2 className="text-[12px]" style={HEAD}>
              Conflicting labels
            </h2>
            <p className="mt-2 text-[14px]" style={{ color: MUTED }}>
              Named here because they may look like axSpA without fully explaining the findings.
            </p>
            <div className="mt-2">
              <EvidenceList items={conflictItems} />
            </div>
          </Frame>
        ) : null}

        {tab === "criteria" ? (
          <Frame>
            <h2 className="text-[12px]" style={HEAD}>
              Criteria met and missing
            </h2>
            <p className="mt-2 text-[14px]" style={{ color: MUTED }}>
              Filter by status to see only what is still open.
            </p>
            {summary.status === "loading" ? (
              <p className="mt-4 text-[14px]" style={{ color: MUTED }} aria-live="polite">
                Loading the criteria…
              </p>
            ) : summary.status === "error" ? (
              <p className="mt-4 text-[14px]" style={{ color: MUTED }} role="alert">
                Could not load the criteria. Try again.
              </p>
            ) : (
              <div className="mt-4">
                <DataTable
                  columns={[
                    { key: "criterion_name", label: "Criterion" },
                    { key: "status", label: "Status" },
                    { key: "detail", label: "Detail" },
                  ]}
                  rows={
                    (summary.data.criteria || []).length
                      ? summary.data.criteria.map((r, i) => ({
                          id: c.id + "-cr-" + i,
                          criterion_name: r.criterion,
                          status: r.met ? "Met" : "Missing",
                          detail: "",
                        }))
                      : c.criteria.map((r, i) => ({
                          id: c.id + "-cr-" + i,
                          criterion_name: r[0],
                          status: r[1],
                          detail: r[2],
                        }))
                  }
                  searchKeys={["criterion_name", "detail"]}
                  filterKey="status"
                  pageSize={8}
                  emptyText="No criterion matches that filter."
                />
              </div>
            )}
          </Frame>
        ) : null}

        {tab === "workup" ? (
          <Frame>
            <h2 className="text-[12px]" style={HEAD}>
              Suggested workup, with the reasoning
            </h2>
            {c.workup.length ? (
              <>
                <div className="mt-4">
                  <DataList items={c.workup} layout="rows" state="ready" />
                </div>
                <p className="mt-5 text-[13px] leading-5" style={{ color: MUTED }}>
                  Suggestions only. DiagnosAI does not order, schedule, treat or bill, and it does
                  not diagnose.
                </p>
              </>
            ) : (
              <div className="mt-4">
                <Empty
                  title="No workup suggested yet"
                  description="With seven months of history and an unfinished intake, a test list would read as a plan it cannot support. Fill the What we need list first, then rescore."
                  action={
                    <Button variant="secondary" onClick={() => navigate("intake")}>
                      Open the symptom intake
                    </Button>
                  }
                />
              </div>
            )}
          </Frame>
        ) : null}

        {tab === "decision" ? (
          <div className="space-y-6">
            <Frame>
              <h2 className="text-[12px]" style={HEAD}>
                Your decision
              </h2>
              {decisionState.status === "loading" ? (
                <p
                  className="mt-3 text-[14px] leading-6"
                  style={{ color: MUTED }}
                  aria-live="polite"
                >
                  Loading your decision…
                </p>
              ) : decision && !editing ? (
                <div className="ds-in mt-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <Badge variant="accent">{decision.decision}</Badge>
                    <span
                      className="text-[13px]"
                      style={{ color: MUTED, fontVariantNumeric: "tabular-nums" }}
                    >
                      Recorded {decision.when}
                    </span>
                  </div>
                  <p className="mt-3 text-[15px] leading-6">{decision.reason}</p>
                  <Button className="mt-5" variant="secondary" onClick={() => setEditing(true)}>
                    <Edit size={14} aria-hidden="true" /> Change decision
                  </Button>
                </div>
              ) : (
                <>
                  <p className="mt-2 text-[14px] leading-6" style={{ color: MUTED }}>
                    Agree, disagree or hold. The reason is stored against the case and used to tune
                    the engine.
                  </p>
                  <div className="mt-4">
                    <DataForm
                      fields={DEC_FIELDS}
                      defaultValues={decision || {}}
                      submitLabel="Record decision"
                      successMessage="Decision recorded against this case."
                      onSubmit={submitDecision}
                    />
                  </div>
                  {decisionError ? (
                    <p className="mt-3 text-[14px] leading-6" style={{ color: MUTED }} role="alert">
                      {decisionError}
                    </p>
                  ) : null}
                </>
              )}
            </Frame>

            <Frame>
              <h2 className="text-[12px]" style={HEAD}>
                Workup outcome
              </h2>
              {c.tier === "Insufficient history" ? (
                <p className="mt-3 text-[15px] leading-6">
                  There is nothing to record yet. A case at Insufficient history has no flag to
                  lower, and a negative result here would not become a Low.
                </p>
              ) : outcome ? (
                <div className="ds-in mt-4 text-[15px] leading-6">
                  <p style={{ fontVariantNumeric: "tabular-nums" }}>
                    HLA-B27 {outcome.hla_b27}. CRP {outcome.crp}. SI-joint MRI {outcome.mri}.
                    Recorded {outcome.when}.
                  </p>
                  {outcome.details ? (
                    <p className="mt-2" style={{ color: MUTED }}>
                      {outcome.details}
                    </p>
                  ) : null}
                  <div className="mt-4 p-4" style={{ border: "1px solid " + brand.accentColor }}>
                    {ruledOut ? (
                      <>
                        <p className="text-[12px]" style={HEAD}>
                          Tier lowered to Low
                        </p>
                        <p className="mt-2">
                          The patient's visit-prep update now reads: your tests for inflammation and
                          the HLA-B27 marker came back clear, and the scan of your lower back joints
                          showed no inflammation. Nothing in this round points to a long-term
                          inflammatory cause.
                        </p>
                      </>
                    ) : (
                      <>
                        <p className="text-[12px]" style={HEAD}>
                          Tier unchanged at {tier}
                        </p>
                        <p className="mt-2">
                          Not every result came back clear, so the workup does not rule the pattern
                          out. The patient's visit-prep sheet is unchanged.
                        </p>
                      </>
                    )}
                  </div>
                </div>
              ) : outcomeOpen ? (
                <div className="ds-in mt-4">
                  <p className="text-[14px] leading-6" style={{ color: MUTED }}>
                    Record what came back. A clear result on all three lowers the tier and
                    regenerates the patient's visit-prep update.
                  </p>
                  <div className="mt-4">
                    <DataForm
                      fields={OUT_FIELDS}
                      submitLabel="Review and record"
                      successMessage="Checked. Confirm below to write it to the case."
                      onSubmit={(v) => setPending(v)}
                    />
                  </div>
                  <Button
                    className="mt-4"
                    variant="ghost"
                    onClick={() => {
                      setOutcomeOpen(false);
                      setPending(null);
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <>
                  <p className="mt-2 text-[14px] leading-6" style={{ color: MUTED }}>
                    HLA-B27, CRP and SI-joint MRI. Recording a clear result on all three lowers the
                    tier.
                  </p>
                  <Button className="mt-4" onClick={() => setOutcomeOpen(true)}>
                    Record workup outcome
                  </Button>
                </>
              )}

              {pending ? (
                <div
                  className="ds-in mt-5 p-5"
                  role="alertdialog"
                  aria-label="Confirm the workup outcome"
                  style={{ border: "1px solid " + brand.primaryColor }}
                >
                  <p className="text-[12px]" style={HEAD}>
                    Confirm
                  </p>
                  <p
                    className="mt-2 text-[15px] leading-6"
                    style={{ fontVariantNumeric: "tabular-nums" }}
                  >
                    HLA-B27 {pending.hla_b27}, CRP {pending.crp}, SI-joint MRI {pending.mri}.{" "}
                    {pending.hla_b27 === "Negative" &&
                    pending.crp.indexOf("Negative") === 0 &&
                    pending.mri === "Negative"
                      ? "This moves " +
                        c.name +
                        " from " +
                        c.tier +
                        " to Low and regenerates the patient's update."
                      : "This is kept on the case and the tier stays at " + c.tier + "."}
                  </p>
                  {outcomeError ? (
                    <p className="mt-3 text-[14px] leading-6" style={{ color: MUTED }} role="alert">
                      {outcomeError}
                    </p>
                  ) : null}
                  <div className="mt-4 flex gap-3">
                    <Button
                      variant="secondary"
                      onClick={() => {
                        setPending(null);
                        setOutcomeError("");
                      }}
                    >
                      Cancel
                    </Button>
                    <Button
                      disabled={outcomeSubmitting}
                      onClick={async () => {
                        setOutcomeSubmitting(true);
                        setOutcomeError("");
                        // AC-043: the outcome is captured, and the tier lowered, through the
                        // workup-outcome endpoint, not a client-side guess at its rule.
                        const { data, error } = await api.POST(
                          "/patients/{patient_id}/workup-outcome",
                          {
                            params: { path: { patient_id: c.id } },
                            body: { hlaB27: pending.hla_b27, crp: pending.crp, mri: pending.mri },
                          },
                        );
                        setOutcomeSubmitting(false);
                        if (error || !data) {
                          setOutcomeError(
                            (error && error.detail) ||
                              "Could not record the workup outcome. Try again.",
                          );
                          return;
                        }
                        setOutcomes({
                          ...outcomes,
                          [c.id]: { ...pending, when: "Just now", tierLowered: data.tierLowered },
                        });
                        setPending(null);
                        setOutcomeOpen(false);
                      }}
                    >
                      <Check size={14} aria-hidden="true" /> Record outcome
                    </Button>
                  </div>
                </div>
              ) : null}
            </Frame>
          </div>
        ) : null}

        {tab === "share" ? (
          <Frame>
            <h2 className="text-[12px]" style={HEAD}>
              Share this case
            </h2>
            <p className="mt-2 text-[14px] leading-6" style={{ color: MUTED }}>
              Create a link and a QR code so a clinician can open this case once they sign in.
            </p>
            {shareState === "idle" ? (
              <Button className="mt-4" onClick={createShare}>
                Create a share link
              </Button>
            ) : shareState === "busy" ? (
              <p className="mt-4 text-[14px]" style={{ color: MUTED }} aria-live="polite">
                Creating the share link…
              </p>
            ) : shareState === "error" ? (
              <>
                <p className="mt-4 text-[14px] leading-6" style={{ color: MUTED }} role="alert">
                  {shareError}
                </p>
                <Button className="mt-3" onClick={createShare}>
                  Try again
                </Button>
              </>
            ) : (
              <div className="ds-in mt-4">
                <p className="text-[14px] leading-6">
                  Link for your clinician:{" "}
                  <a href={shareData.shareUrl} style={{ color: brand.primaryColor }}>
                    {shareData.shareUrl}
                  </a>
                </p>
                <img className="mt-4" alt="QR code for this case" src={shareData.qrPayload} />
              </div>
            )}
          </Frame>
        ) : null}
      </div>

      <Rule className="my-8" />
      <p className="pb-4 text-center text-[13px] leading-6" style={{ color: MUTED }}>
        DiagnosAI supports the clinician's decision. It does not diagnose, order, schedule, treat or
        bill.
      </p>
    </div>
  );
}
