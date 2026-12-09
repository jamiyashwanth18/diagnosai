# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Standard authenticated clinician web login plus persona-selection patient access (no real portal/insurer OAuth), with protected sessions and hashed passwords.

Assumption: real health-portal/insurer OAuth is a later production phase, not this PoC. Assumption: US-only regulatory context; no SOC 2/HITRUST certification in the PoC, but the design should not block it later.

**Related:** US-001, US-002, US-003

### EPIC-002 · approved · source: planning:EPIC-002

Ingest supplied synthetic FHIR R4 bundles and claims (hero personas plus labeled metrics cohort) into a canonical internal model following FHIR R4 resource types.

Assumption: synthetic FHIR/claims data is produced externally and supplied as files; the PoC contains no data generator. Assumption: cohort/scale is on the order of the described enriched dataset, not production volumes (load testing out of scope).

**Related:** US-004, US-005, US-006

### EPIC-003 · approved · source: planning:EPIC-003

Unify each patient's records, claims, labs, imaging reports, notes and patient-reported symptoms into one provenance-tagged chronological timeline, shared across patient app, clinician case summary and demo replay.

No additional assumptions stated beyond the shared-timeline goal.

**Related:** US-007, US-008

### EPIC-004 · approved · source: planning:EPIC-004

A ~10-minute, one-question-per-screen symptom intake with a plain 'why we ask' per question, storing answers as 'You told us' data feeding the timeline and scoring.

Per the FDA non-device CDS boundary, the intake never shows a risk score or names a likely disease.

**Related:** US-009, US-010

### EPIC-005 · approved · source: planning:EPIC-005

A plain-language, shareable (link/QR) visit-prep summary -- timeline, patterns worth raising, suggested questions -- that also carries the non-alarming post-workup update.

Never shows a risk score or names a likely disease, for the flagged-then-negative journey as well as the general case.

**Related:** US-011, US-012, US-013

### EPIC-006 · approved · source: planning:EPIC-006

A transparent ASAS/SPARTAN rules engine plus an offline-trained ML model (inference only) produces risk tiers with evidence for/against, look-alike handling, insufficient-history handling, and a pluggable condition pack; must pass all seven scripted journeys.

Assumptions: the trained ML model artifact is supplied externally and loaded for inference only (no in-app training/retraining); evidence output is confined to the clinician side.

**Related:** US-014, US-015, US-016, US-017, US-018, US-019, US-020

### EPIC-007 · approved · source: planning:EPIC-007

A clinician dashboard listing patients sorted by risk tier, each with a one-line reason and reachable-history indication, as the clinician's post-sign-in landing screen.

No additional assumptions stated beyond its role as the triage landing screen.

**Related:** US-021

### EPIC-008 · approved · source: planning:EPIC-008

A one-page case summary (tier, evidence linked to source, criteria met/missing, suggested workup with reasoning) plus clinician decision capture (agree/disagree/need more info) stored to tune the engine.

Explicitly not a diagnosis tool and does not order, schedule, treat or bill.

**Related:** US-022, US-023, US-024

### EPIC-009 · approved · source: planning:EPIC-009

Extract axSpA-relevant signals (e.g. sacroiliitis wording, inflammatory back pain) from imaging-report and clinical-note text via an LLM, feeding the timeline and scoring with source preserved.

Assumption: requires an API credential (e.g. a key set via configuration such as <your-api-key>); no imaging pixels are processed, only report text.

**Related:** US-025

### EPIC-010 · approved · source: planning:EPIC-010

A demo 'odyssey replay' showing 'what happened' versus 'with the copilot' for a persona (lead time gained, facts nobody connected), supporting the under-60-second demo run and cohort metrics.

No additional assumptions stated beyond supporting the live-demo narrative.

**Related:** US-026, US-027, US-028

### EPIC-011 · approved · source: planning:EPIC-011

A basic runnable project structure with REST APIs behind both app sides, database integration for the canonical FHIR model and captured decisions, and basic setup/operations documentation.

Assumption: payments are not applicable to this PoC. Assumption: no production security certification in the PoC though the design should not block it later.

**Related:** US-029, US-030
<!-- sdlc:auto:end narrative -->
