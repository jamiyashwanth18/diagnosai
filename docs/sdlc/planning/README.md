# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Covers clinician authenticated login and patient persona selection via invite link (no real portal/insurer OAuth in this PoC). Sessions must be protected and expire as expected, with passwords stored hashed.

Goal: clinician access is a standard authenticated web login; patient access in the demo is persona selection via an invite link (no real portal/insurer OAuth). Sessions are protected and end when expected, and passwords are stored hashed. Assumptions: real health-portal/insurer OAuth is a later production phase, not this PoC; US-only regulatory context with no SOC 2/HITRUST certification in the PoC, but the design should not block it later.

**Related:** US-001, US-002, US-003

### EPIC-002 · approved · source: planning:EPIC-002

Covers ingesting externally supplied synthetic FHIR R4 bundles and claims (hero personas plus a labeled metrics cohort) into a canonical internal model following FHIR R4 resource types.

Goal: the PoC ingests supplied synthetic FHIR R4 bundles and claims (scripted hero personas plus a labeled metrics cohort) and stores them in a canonical internal model that follows FHIR R4 resource types. Assumptions: synthetic FHIR/claims data is produced externally and supplied as files; the PoC contains no data generator. Cohort/scale is on the order of the described enriched dataset, not production volumes (load testing is out of scope).

**Related:** US-004, US-005, US-006

### EPIC-003 · approved · source: planning:EPIC-003

Unifies each patient's records, claims, labs, imaging reports, notes and patient-reported symptoms into one chronological timeline, tagged by source (Record / Insurance claim / You told us).

Goal: each patient's records, claims, labs, imaging reports, notes and patient-reported symptoms are unified into one chronological timeline, with every item tagged by source so gaps and provenance are obvious. This timeline is shared by the patient app, the clinician case summary and the demo replay.

**Related:** US-007, US-008

### EPIC-004 · approved · source: planning:EPIC-004

Delivers a ~10-minute, one-question-per-screen symptom intake with a 'why we ask' explanation per question, stored as patient-reported data, while staying within the FDA non-device CDS boundary.

Goal: a ~10-minute, one-question-per-screen symptom intake covering stiffness, night pain, NSAID response, family history and a body map, each with a plain 'why we ask'. Answers are stored as patient-reported data tagged 'You told us' and feed the timeline and scoring. Per the FDA non-device CDS boundary, the intake never shows a risk score or names a likely disease.

**Related:** US-009, US-010

### EPIC-005 · approved · source: planning:EPIC-005

Produces a plain-language, shareable patient visit-prep sheet with patterns worth raising and suggested questions, including a non-alarming post-workup update, without ever showing a risk score or naming a disease.

Goal: from the same data, the patient receives a plain-language visit-prep summary: their timeline in plain language, patterns worth raising, and suggested questions to ask. It is shareable with a clinician via link or QR code. It never shows a risk score or names a likely disease. It also carries the non-alarming post-workup update for the flagged-then-negative journey.

**Related:** US-011, US-012, US-013

### EPIC-006 · approved · source: planning:EPIC-006

Delivers the clinician-side risk tier via a transparent ASAS/SPARTAN rules engine plus a pre-trained ML model loaded as a static inference artifact, handling all seven scripted journeys with sourced evidence and a pluggable condition pack.

Goal: the clinician-side risk tier is produced by a transparent ASAS/SPARTAN rules engine plus a machine-learning model trained offline and loaded as a static inference artifact. It must correctly handle all seven scripted journeys and produce risk tiers High/Moderate/Low/Insufficient history, with evidence for and against and conflicting record labels named, and 100% of flags linked to source. Condition logic is a pluggable 'condition pack'. Assumptions: the trained ML model artifact is supplied externally and loaded for inference only (no in-app training/retraining); evidence output is confined to the clinician side.

**Related:** US-014, US-015, US-016, US-017, US-018, US-019, US-020

### EPIC-007 · approved · source: planning:EPIC-007

Provides the clinician's landing dashboard: a worklist of patients sorted by risk tier, each with a one-line reason and reachable-history indication, for triage.

Goal: a clinician dashboard listing patients sorted by risk tier, each with a one-line reason and how much history is reachable, so the clinician can triage. The worklist is the clinician's landing screen after sign-in.

**Related:** US-021

### EPIC-008 · approved · source: planning:EPIC-008

Delivers the one-page clinician case summary (risk tier, sourced top evidence, evidence for/against, criteria, suggested workup with reasoning) and captures the clinician's agree/disagree/need-more-info decision. Explicitly not a diagnosis tool and performs no ordering, scheduling, treatment or billing.

Goal: a one-page case summary showing risk tier, top evidence each linked to source, evidence for and against with conflicting labels named, ASAS/SPARTAN criteria met/missing, and a suggested workup with reasoning (CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral). The clinician records a decision (agree/disagree/need more info) with a reason, stored to tune the engine. It is explicitly not a diagnosis tool and does not order, schedule, treat or bill.

**Related:** US-022, US-023, US-024

### EPIC-009 · approved · source: planning:EPIC-009

Extracts axSpA-relevant signals (e.g. sacroiliitis wording, inflammatory back pain) from imaging-report and clinical-note text via an LLM, preserving source, text-only (no image pixels).

Goal: imaging-report and clinical-note signals are extracted via an LLM over report text. Assumption: this requires an API credential (e.g. a key set via configuration such as <your-api-key>); no imaging pixels are processed, only report text. Extracted signals feed the timeline and scoring with their source preserved.

**Related:** US-025

### EPIC-010 · approved · source: planning:EPIC-010

Provides a demo 'odyssey replay' contrasting 'what happened' versus 'with the copilot' for a persona, the lead time gained and unconnected facts, plus a fast ingest-to-summary demo run and cohort metrics.

Goal: a demo 'odyssey replay' that shows 'what happened' versus 'with the copilot' for a persona, including the lead time gained and the facts nobody connected. Supports the <60-second ingest-to-summary demo run and cohort metrics backing the story.

**Related:** US-026, US-027, US-028

### EPIC-011 · approved · source: planning:EPIC-011

Covers the basic runnable project structure: REST APIs behind both app sides, database integration for the canonical FHIR model and captured decisions, and documentation for setup, supplying synthetic data/model artifact, and configuring the LLM credential.

Goal: a basic runnable project structure with REST APIs behind the two app sides, database integration for the canonical FHIR model and captured decisions, and basic documentation covering setup, supplying synthetic data and the model artifact, and configuring the LLM credential. Assumptions: payments are not applicable to this PoC; no production security certification in the PoC though the design should not block it later.

**Related:** US-029, US-030

### SPRINT-1 · approved · source: planning:SPRINT-1

First sprint of the approved v1 plan, standing up foundational infrastructure and clinician auth.

Sprint 1 - Foundation. Goal: stand up the API/DB scaffold, clinician authentication, the canonical FHIR schema, and setup docs. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.

### SPRINT-2 · approved · source: planning:SPRINT-2

Second sprint of the approved v1 plan, focused on ingestion and persona selection.

Sprint 2 - Ingestion & Personas. Goal: ingest supplied synthetic FHIR/claims data, manage patients, and enable persona selection. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.

### SPRINT-3 · approved · source: planning:SPRINT-3

Third sprint of the approved v1 plan, delivering the timeline, signal extraction and intake flow.

Sprint 3 - Timeline, Extraction & Intake. Goal: deliver the merged patient timeline, LLM signal extraction, and the symptom intake flow. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.

### SPRINT-4 · approved · source: planning:SPRINT-4

Fourth sprint of the approved v1 plan, delivering the core scoring engine and visit-prep sheet.

Sprint 4 - Scoring Engine Core. Goal: deliver the rules+model risk tier, visit-prep sheet, insufficient-history handling and workup-outcome capture. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.

### SPRINT-5 · approved · source: planning:SPRINT-5

Fifth sprint of the approved v1 plan, delivering evidence output, condition pack and worklist.

Sprint 5 - Evidence, Condition Pack & Worklist. Goal: deliver evidence for/against, the pluggable condition pack, case sharing, and the clinician worklist. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.

### SPRINT-6 · approved · source: planning:SPRINT-6

Sixth sprint of the approved v1 plan, delivering look-alike handling and the case summary.

Sprint 6 - Look-alikes & Case Summary. Goal: deliver look-alike handling, the post-workup patient update, demo-run performance, and the one-page case summary. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.

### SPRINT-7 · approved · source: planning:SPRINT-7

Seventh and final sprint of the approved v1 plan, validating all scripted journeys and finishing demo features.

Sprint 7 - Demo Readiness. Goal: validate all seven scripted journeys and ship suggested workup, decision capture, odyssey replay and cohort metrics. Capacity: 20 points. Specific story/task-to-sprint assignment was not provided in this input beyond the sprint goal.
<!-- sdlc:auto:end narrative -->
