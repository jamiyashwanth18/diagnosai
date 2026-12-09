# Traceability Matrix

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start legend -->
Built from recorded links, not written by a model: requirement key → plan item (`source_stable_key`) → development ticket (`stable_key`) → the ticket's test steps → the last live deployment that started after the work finished. **AC tests** counts the story's acceptance criteria that have a test case, and those whose test cases all passed in the latest finished E2E run. **Tests** counts the tests written for the story, and **Result** how many last passed, how many failed and when, as of this page's generation; the Documentation tab shows them live.
<!-- sdlc:auto:end legend -->

<!-- sdlc:auto:start matrix -->
| Requirement | Epic | Title | Plan items | Sprint | Design | Code | Commits | Ticket | Test step | Tests | Result | AC tests | Deployed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US-001 | EPIC-001 | Clinician web login | US-001 | 1 | POST /auth/login, api, clinician, clinician_web, postgres, session | backend/tests/integration/test_auth.py, backend/tests/integration/test_us001_login.py, backend/tests/unit/test_auth.py, frontend/src/screens/SignIn.test.tsx, frontend/src/screens/SignIn.tsx | e58c8d5 | delivered | succeeded | 0 | No tests | 0/3 tested · 0/3 passing | 52aedd0a96be |
| US-002 | EPIC-001 | Session expiry and sign-out | US-002 | 1 | POST /auth/logout, api, clinician, postgres, session | .env.example, README.md, backend/alembic/versions/0004_user_active.py, backend/app/auth.py, backend/app/models.py +6 more | dde6937 | delivered | succeeded | 0 | No tests | 0/3 tested · 0/3 passing | 52aedd0a96be |
| US-003 | EPIC-001 | Patient persona selection via invite link | US-003 | 2 | GET /invite/{token}/personas, api, invite_link, patient_web, persona | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-004 | EPIC-002 | Ingest supplied synthetic FHIR bundles and claims | US-004, US-004-T1, US-004-T2, US-004-T3, US-004-T4 | 2 | GET /ingest/{job_id}, POST /ingest, api, fhir_resource, persona, pipeline_job, pipeline_worker, postgres, s3 | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-005 | EPIC-002 | Canonical FHIR R4 internal data model | US-005 | 1 | api, fhir_resource, postgres | backend/alembic/versions/0002_fhir_resource.py, backend/app/errors.py, backend/app/models.py, backend/app/schemas.py, backend/app/services.py +2 more | 5724e2c | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 52aedd0a96be |
| US-006 | EPIC-002 | Browse and manage ingested patients | US-006 | 2 | DELETE /patients/{id}, GET /patients, GET /patients/{id}/resources/{resource_id}, api, clinician_web, fhir_resource, persona, postgres | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-007 | EPIC-003 | Merged chronological timeline | US-007 | 3 | GET /patients/{id}/timeline, api, fhir_resource, intake_response, patient_web, postgres | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-008 | EPIC-003 | Timeline drill-down to source | US-008 | 3 | GET /patients/{id}/resources/{resource_id}, api, clinician_web, fhir_resource, patient_web | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-009 | EPIC-004 | One-question-per-screen symptom intake | US-009 | 3 | POST /patients/{id}/intake, api, intake_response, patient_web | — | — | not started | not run | 0 | No tests | 0/4 tested · 0/4 passing | — |
| US-010 | EPIC-004 | Intake stays within the CDS patient boundary | US-010 | 3 | intake_response, patient_web | — | — | not started | not run | 0 | No tests | 0/1 tested · 0/1 passing | — |
| US-011 | EPIC-005 | Plain-language visit-prep sheet | US-011 | 4 | GET /patients/{id}/visit-prep, api, fhir_resource, intake_response, patient_web, postgres | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-012 | EPIC-005 | Share case via link or QR code | US-012 | 5 | GET /shared/{token}, POST /patients/{id}/share, api, clinician_web, patient_web, share_link | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-013 | EPIC-005 | Non-alarming post-workup patient update | US-013 | 6 | GET /patients/{id}/visit-prep, api, patient_web, workup_outcome | — | — | not started | not run | 0 | No tests | 0/1 tested · 0/1 passing | — |
| US-014 | EPIC-006 | Rules-plus-model risk tier | US-014, US-014-T1, US-014-T2, US-014-T3, US-014-T4 | 4 | POST /patients/{id}/score, api, criteria_result, postgres, s3, score_result, scoring_engine | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-015 | EPIC-006 | Evidence for and against with conflicting labels | US-015 | 5 | POST /patients/{id}/score, api, evidence_item, postgres, score_result, scoring_engine | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-016 | EPIC-006 | Look-alike handling with named alternative | US-016 | 6 | evidence_item, score_result, scoring_engine | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-017 | EPIC-006 | Insufficient-history tier, never false reassurance | US-017 | 4 | score_result, scoring_engine | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-018 | EPIC-006 | Flagged-then-negative-workup outcome capture | US-018 | 4 | POST /patients/{id}/workup-outcome, api, postgres, score_result, scoring_engine, workup_outcome | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-019 | EPIC-006 | All seven scripted journeys pass | US-019 | 7 | evidence_item, score_result, scoring_engine | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-020 | EPIC-006 | Pluggable condition pack | US-020 | 5 | condition_pack, scoring_engine | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-021 | EPIC-007 | Risk-sorted worklist dashboard | US-021 | 5 | GET /worklist, api, clinician_web, persona, score_result | — | — | not started | not run | 0 | No tests | 0/4 tested · 0/4 passing | — |
| US-022 | EPIC-008 | One-page case summary | US-022 | 6 | GET /patients/{id}/case-summary, api, clinician_web, criteria_result, evidence_item, score_result | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-023 | EPIC-008 | Suggested workup with reasoning | US-023 | 7 | GET /patients/{id}/case-summary, api, scoring_engine, suggested_workup | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-024 | EPIC-008 | Decision capture | US-024 | 7 | GET /patients/{id}/decision, POST /patients/{id}/decision, api, decision, postgres | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-025 | EPIC-009 | Extract signals from report and note text | US-025 | 3 | extracted_signal, fhir_resource, llm_extractor, postgres, s3 | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-026 | EPIC-010 | Side-by-side odyssey replay | US-026 | 7 | GET /patients/{id}/odyssey-replay, api, clinician_web, fhir_resource, score_result | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-027 | EPIC-010 | Ingest-to-summary demo run | US-027 | 6 | pipeline_job, pipeline_worker, redis | — | — | not started | not run | 0 | No tests | 0/1 tested · 0/1 passing | — |
| US-028 | EPIC-010 | Cohort metrics view | US-028 | 7 | GET /cohort/metrics, api, clinician_web, persona, postgres, score_result | — | — | not started | not run | 0 | No tests | 0/1 tested · 0/1 passing | — |
| US-029 | EPIC-011 | REST APIs and database integration | US-029 | 1 | api, postgres | backend/alembic/versions/0002_patients.py, backend/app/auth.py, backend/app/errors.py, backend/app/main.py, backend/app/models.py +34 more | af283f7 | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 52aedd0a96be |
| US-030 | EPIC-011 | Basic setup and operations documentation | US-030 | 1 | — | .env.example, README.md, backend/tests/integration/test_us030_setup_docs.py | a3dd560 | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 52aedd0a96be |
<!-- sdlc:auto:end matrix -->
