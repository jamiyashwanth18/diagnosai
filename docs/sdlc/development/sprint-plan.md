# Sprint Plan

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start sprints -->
## Sprint 1: Sprint 1 - Foundation

Stand up the API/DB scaffold, clinician authentication, the canonical FHIR schema, and setup docs.

Capacity: 20 points · Committed: 20

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-001 | Story | Clinician web login | 5 | backend-agent | US-029 |
| US-002 | Story | Session expiry and sign-out | 3 | backend-agent | US-001 |
| US-005 | Story | Canonical FHIR R4 internal data model | 5 | backend-agent | US-029 |
| US-029 | Story | REST APIs and database integration | 5 | backend-agent | — |
| US-030 | Story | Basic setup and operations documentation | 2 | devops-agent | US-029 |

## Sprint 2: Sprint 2 - Ingestion & Personas

Ingest supplied synthetic FHIR/claims data, manage patients, and enable persona selection.

Capacity: 20 points · Committed: 16

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-003 | Story | Patient persona selection via invite link | 5 | frontend-agent | US-004 |
| US-004 | Story | Ingest supplied synthetic FHIR bundles and claims | 8 | backend-agent | US-005, US-029 |
| ↳ US-004-T1 | Task | Implement FHIR R4 bundle and claims file parser | — | backend-agent | — |
| ↳ US-004-T2 | Task | Implement POST /ingest endpoint with async job tracking | — | backend-agent | — |
| ↳ US-004-T3 | Task | Implement format validation with atomic rollback on failure | — | backend-agent | — |
| ↳ US-004-T4 | Task | Implement GET /ingest/{job_id} status polling | — | backend-agent | — |
| US-006 | Story | Browse and manage ingested patients | 3 | frontend-agent | US-004 |

## Sprint 3: Sprint 3 - Timeline, Extraction & Intake

Deliver the merged patient timeline, LLM signal extraction, and the symptom intake flow.

Capacity: 20 points · Committed: 20

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-007 | Story | Merged chronological timeline | 5 | backend-agent | US-004, US-005 |
| US-008 | Story | Timeline drill-down to source | 3 | frontend-agent | US-007 |
| US-009 | Story | One-question-per-screen symptom intake | 5 | frontend-agent | US-003 |
| US-010 | Story | Intake stays within the CDS patient boundary | 2 | frontend-agent | US-009 |
| US-025 | Story | Extract signals from report and note text | 5 | integration-agent | US-004 |

## Sprint 4: Sprint 4 - Scoring Engine Core

Deliver the rules+model risk tier, visit-prep sheet, insufficient-history handling and workup-outcome capture.

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-011 | Story | Plain-language visit-prep sheet | 5 | backend-agent | US-007, US-009 |
| US-014 | Story | Rules-plus-model risk tier | 8 | backend-agent | US-004, US-005, US-009, US-025 |
| ↳ US-014-T1 | Task | Implement ASAS/SPARTAN rules evaluation against patient data | — | backend-agent | — |
| ↳ US-014-T2 | Task | Load static ML model artifact from S3 and wire inference call | — | backend-agent | — |
| ↳ US-014-T3 | Task | Implement POST /patients/{id}/score endpoint | — | backend-agent | — |
| ↳ US-014-T4 | Task | Implement criteria met/missing reporting | — | backend-agent | — |
| US-017 | Story | Insufficient-history tier, never false reassurance | 3 | backend-agent | US-014 |
| US-018 | Story | Flagged-then-negative-workup outcome capture | 3 | backend-agent | US-014 |

## Sprint 5: Sprint 5 - Evidence, Condition Pack & Worklist

Deliver evidence for/against, the pluggable condition pack, case sharing, and the clinician worklist.

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-012 | Story | Share case via link or QR code | 3 | backend-agent | US-011 |
| US-015 | Story | Evidence for and against with conflicting labels | 5 | backend-agent | US-014 |
| US-020 | Story | Pluggable condition pack | 5 | backend-agent | US-014 |
| US-021 | Story | Risk-sorted worklist dashboard | 5 | frontend-agent | US-001, US-014, US-017 |

## Sprint 6: Sprint 6 - Look-alikes & Case Summary

Deliver look-alike handling, the post-workup patient update, demo-run performance, and the one-page case summary.

Capacity: 20 points · Committed: 16

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-013 | Story | Non-alarming post-workup patient update | 3 | backend-agent | US-018, US-011 |
| US-016 | Story | Look-alike handling with named alternative | 5 | backend-agent | US-015, US-020 |
| US-022 | Story | One-page case summary | 5 | frontend-agent | US-015, US-021 |
| US-027 | Story | Ingest-to-summary demo run | 3 | devops-agent | US-004, US-014, US-025 |

## Sprint 7: Sprint 7 - Demo Readiness

Validate all seven scripted journeys and ship suggested workup, decision capture, odyssey replay and cohort metrics.

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-019 | Story | All seven scripted journeys pass | 5 | qa-agent | US-014, US-015, US-016, US-017, US-018, US-025 |
| US-023 | Story | Suggested workup with reasoning | 3 | backend-agent | US-022 |
| US-024 | Story | Decision capture | 3 | backend-agent | US-022 |
| US-026 | Story | Side-by-side odyssey replay | 5 | frontend-agent | US-007, US-014, US-019 |
| US-028 | Story | Cohort metrics view | 3 | backend-agent | US-004, US-014, US-019 |

## Unscheduled

_Nothing unscheduled._
<!-- sdlc:auto:end sprints -->
