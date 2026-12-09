# Architecture

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Overview

### ARCH-COMP-PATIENT-WEB · approved · source: architecture:patient_web

Patient Web App is a React 19 mobile-responsive SPA served from its own origin, covering invite-link persona selection, merged timeline, one-question-per-screen intake, body map, and a QR-shareable visit-prep sheet.

Component: patient_web. Technology: React 19. Role: mobile-responsive single-page app for patients/personas. Capabilities per architecture: invite-link persona selection (no clinician login), a merged chronological timeline view, one-question-per-screen intake flow, a body map input, and a QR-shareable visit-prep sheet. Design constraint called out explicitly: this app never shows a risk score or a named disease, to stay within the FDA non-device CDS boundary.

### ARCH-COMP-CLINICIAN-WEB · approved · source: architecture:clinician_web

Clinician Web App is a data-dense React 19 SPA, served from its own origin, for authenticated clinician login, a risk-sorted worklist, one-page case summaries with drill-down, decision capture, odyssey replay and cohort metrics.

Component: clinician_web. Technology: React 19. Role: data-dense single-page app for clinicians. Capabilities per architecture: authenticated login, risk-sorted worklist, one-page case summary with one-click drill-down to source records, clinician decision capture (agree/disagree/need more info with reason), 'odyssey replay' (what happened vs with-copilot comparison), and cohort-level metrics. Built from the same React 19 codebase/shared component library as the patient app so timeline and evidence UI render identically on both sides.

### ARCH-COMP-API · approved · source: architecture:api

FastAPI 0.115 backend exposes the REST API for auth/sessions, ingestion, timeline, intake, visit-prep, sharing, worklist, case summary, scoring triggers and decision capture, enforcing Bearer-token auth and per-persona data isolation.

Component: api. Technology: FastAPI 0.115 (Python). Responsibilities: authentication and session management, FHIR/claims ingestion entry point, timeline retrieval, intake submission, visit-prep sheet generation, share-link creation/resolution, risk-sorted worklist, case-summary assembly, scoring triggers, and decision capture endpoints. Enforces Bearer-token authentication (opaque server-side session tokens, no cookies) and persona data isolation across the two separate SPA origins. See ARCH-API-SURFACE for the full endpoint list and ARCH-PATH-LOGIN for the auth flow.

### ARCH-COMP-PIPELINE-WORKER · approved · source: architecture:pipeline_worker

The Ingestion & Scoring Pipeline Worker is an RQ worker on the same FastAPI codebase that consumes the Redis queue to run the per-patient pipeline: unify records, LLM-extract signals, apply condition-pack rules, and score the model, tracking progress for the UI.

Component: pipeline_worker. Technology: Python (RQ worker on FastAPI 0.115 codebase). Executes the multi-step pipeline per patient persona: (1) unify ingested records into the canonical model, (2) run LLM extraction, (3) apply condition-pack rules, (4) score the static ML model. Tracks per-job current step and status for UI progress polling, with the overall goal of keeping the end-to-end run under 60 seconds. See ARCH-PATH-INGEST for the full critical-path narrative.

**Related:** ARCH-COMP-SCORING-ENGINE, ARCH-COMP-LLM-EXTRACTOR

### ARCH-COMP-SCORING-ENGINE · approved · source: architecture:scoring_engine

The Rules + Model Scoring Engine is a transparent, config-driven ASAS/SPARTAN rules engine combined with static ML inference, producing one tier (High/Moderate/Low/Insufficient history) with fully source-linked evidence.

Component: scoring_engine. Technology: Python (scikit-learn inference + config-driven rules). Loads the active condition-pack config, evaluates ASAS/SPARTAN criteria against the unified timeline and extracted signals, and runs the pre-trained static ML model for inference only (not training). Output: exactly one tier, evidence for/against, conflicting labels, criteria met/missing, and a suggested workup -- every flag linked to its source record (100% traceability requirement). Insufficient reachable history yields the dedicated 'Insufficient history' tier rather than 'Low'. See ARCH-PATH-SCORING for the full critical-path narrative.

### ARCH-COMP-LLM-EXTRACTOR · approved · source: architecture:llm_extractor

The LLM Signal Extractor calls Anthropic Claude over free-text DiagnosticReport/DocumentReference content to extract axSpA signals (sacroiliitis wording, inflammatory back pain), linking each signal to its source text.

Component: llm_extractor. Technology: Python (Anthropic SDK). Processes report text only -- explicitly does not process imaging pixels. Extracts axSpA-relevant signals (sacroiliitis wording, inflammatory back pain phrasing) and links each extracted signal to the originating source text snippet. If no Anthropic API credential is configured, it reports the missing credential clearly rather than failing silently. See ARCH-PATH-LLM for the full critical-path narrative including Redis cache-first behavior.

### ARCH-COMP-POSTGRES · approved · source: architecture:postgres

PostgreSQL 16 is the system of record, storing FHIR R4 bundles as JSONB alongside relational tables for personas, timeline, extracted signals, scores, evidence-to-source links, decisions, sessions and condition packs.

Component: postgres. Technology: PostgreSQL 16. Stores FHIR R4 bundles natively as JSONB while relational tables carry ordered timeline data, 100%-traceable evidence-to-source links, and clinician decisions. One database serves both the document-shaped FHIR data and the structured scoring/decision data. Full entity list is captured in ARCH-DATA-MODEL.

### ARCH-COMP-REDIS · approved · source: architecture:redis

Redis 7 serves two roles: caching per-report LLM extraction results for deterministic instant replay, and backing the background ingestion/scoring job queue consumed by the pipeline worker.

Component: redis. Technology: Redis 7 (redis:7-alpine container). Role 1 -- cache: stores LLM extraction results keyed by report content so repeated/scripted persona replays are deterministic and instant (cache-first lookup before any Claude call). Role 2 -- queue: backs the background job queue that the pipeline_worker (RQ) consumes to run the ingestion/scoring pipeline.

**Related:** ARCH-COMP-LLM-EXTRACTOR, ARCH-COMP-PIPELINE-WORKER

### ARCH-COMP-S3 · approved · source: architecture:s3

Amazon S3 stores and versions the supplied synthetic FHIR R4 bundles, claims files, the externally-trained static ML model artifact, and case/referral exports.

Component: s3. Technology: Amazon S3. Stores: (1) supplied synthetic FHIR R4 bundles and claims files uploaded for ingestion, (2) the externally-trained static ML model artifact used for inference by scoring_engine, (3) case/referral export files. Versioning noted as a storage characteristic.

### ARCH-PATH-LOGIN · approved · source: architecture:critical_path:Clinician login and session enforcement

Clinician authentication uses email/password verified against a bcrypt hash, issuing an opaque server-side session token returned in the response body (no cookies) that the SPA sends as a Bearer token on every call.

Flow: 1) Clinician submits email/password. 2) Backend verifies the bcrypt password hash. 3) On success, backend creates a server-side session record and returns an opaque token in the response body (not a cookie, since clinician SPA and API are on separate origins). 4) SPA stores the token and sends it as 'Authorization: Bearer <token>' on every subsequent call. 5) Sessions expire after a configured inactivity period and are revoked on sign-out or account deactivation. 6) Failed sign-in attempts return a generic error that does not reveal whether the account exists. Relevant entities: clinician, session. Relevant endpoints: POST /auth/login, POST /auth/logout.

**Related:** ARCH-COMP-API, ARCH-COMP-POSTGRES

### ARCH-PATH-INGEST · approved · source: architecture:critical_path:Ingest-to-summary pipeline under 60 seconds

An operator-uploaded persona FHIR bundle and claims file are validated, stored, and enqueued; the worker unifies records, runs cache-first LLM extraction, applies condition-pack rules, scores the model, and persists the case summary -- all within a 60-second target with progress tracked.

Flow: 1) Operator uploads a supplied persona FHIR bundle and claims file. 2) API validates the FHIR R4 format; invalid format is rejected with no partial record created. 3) API stores a known dataset reference in S3 and enqueues a pipeline job (pipeline_job record, status tracked). 4) Worker unifies records into the canonical model. 5) Worker runs LLM extraction, cache-first via Redis, for deterministic replay. 6) Worker applies the active condition-pack rules. 7) Worker scores the static ML model. 8) Worker persists the case summary (score_result, evidence_item, criteria_result, suggested_workup). Target: entire run completes under 60 seconds, with job status/current step pollable via GET /ingest/{job_id} for progress display. Relevant endpoints: POST /ingest, GET /ingest/{job_id}.

**Related:** ARCH-COMP-API, ARCH-COMP-PIPELINE-WORKER, ARCH-COMP-S3, ARCH-COMP-REDIS

### ARCH-PATH-SCORING · approved · source: architecture:critical_path:Rules + model scoring with evidence and traceability

The scoring engine loads the active condition pack, evaluates ASAS/SPARTAN criteria against the unified timeline, runs the static model, and produces exactly one tier with fully source-linked evidence, conflicting labels, criteria met/missing and a suggested workup.

Flow: 1) Load the active axSpA condition_pack config. 2) Evaluate ASAS/SPARTAN criteria against the unified timeline and extracted_signal records. 3) Run the static ML model for inference. 4) Produce exactly one tier (High/Moderate/Low/Insufficient history) -- insufficient reachable data yields 'Insufficient history', explicitly never 'Low'. 5) Assemble evidence_item records for/against, name any conflicting_label values, list criteria_result (met/missing), and suggested_workup items with reasons. 6) Link 100% of flags/evidence to their source fhir_resource. Relevant entities: condition_pack, score_result, evidence_item, criteria_result, suggested_workup. Relevant endpoints: GET /patients/{id}/case-summary, POST /patients/{id}/score.

**Related:** ARCH-COMP-SCORING-ENGINE

### ARCH-PATH-LLM · approved · source: architecture:critical_path:LLM signal extraction from report text

For each DiagnosticReport/DocumentReference with free text, the extractor checks the Redis cache first, calls Anthropic Claude on a cache miss to pull sacroiliitis and inflammatory-back-pain signals, caches the result, and links each signal to its source text; text only, and missing credentials are reported clearly.

Flow: 1) For each DiagnosticReport/DocumentReference containing free text, check the Redis cache keyed by report content. 2) On a cache hit, return the cached extraction (enables deterministic scripted-persona replay). 3) On a cache miss, call Anthropic Claude to extract sacroiliitis wording and inflammatory-back-pain signals. 4) Cache the result for future deterministic replay. 5) Link each extracted signal to its source text snippet (extracted_signal.source_text_snippet / source_resource_id). Constraint: only text is processed, never imaging pixels. Failure handling: if no Anthropic API credential is configured, the extractor reports the missing credential clearly rather than failing silently -- use a placeholder such as <anthropic-api-key> for any example configuration, never a real-looking value.

**Related:** ARCH-COMP-LLM-EXTRACTOR, ARCH-COMP-REDIS

### ARCH-TECH-FRONTEND · approved · source: architecture:technology_decision:Frontend

React 19 was approved for both SPAs over Vue and Svelte, built from one codebase and shared component library so the merged timeline and evidence UI render identically for patients and clinicians.

Decision: Frontend = React 19. Alternatives considered: Vue, Svelte. Rationale given: a single codebase and shared component library builds both the mobile-responsive patient app and the data-dense clinician app, ensuring the merged timeline and evidence pieces render identically on each side. Served as a Vite static SPA reading the VITE_API_BASE_URL environment variable. Status: approved stack (product owner approved, per phase input status).

**Related:** ARCH-COMP-PATIENT-WEB, ARCH-COMP-CLINICIAN-WEB

### ARCH-TECH-BACKEND · approved · source: architecture:technology_decision:Backend

FastAPI 0.115 was approved over Flask and Django to keep the ML inference artifact, rules engine, condition pack and LLM calls in one Python codebase, with async handlers supporting several Claude calls within the 60-second budget.

Decision: Backend = FastAPI 0.115. Alternatives considered: Flask, Django. Rationale given: keeps the ML inference artifact, the ASAS/SPARTAN rules engine, the condition pack and the LLM calls in one Python language/runtime with the model that produced them; async handlers help run several Claude calls per patient inside the under-60-second ingest-to-summary window. Status: approved stack.

**Related:** ARCH-COMP-API, ARCH-COMP-PIPELINE-WORKER

### ARCH-TECH-DATABASE · approved · source: architecture:technology_decision:Database

PostgreSQL 16 was approved over MongoDB and MySQL to store FHIR R4 bundles as JSONB natively while relational tables carry timeline order, 100%-traceable evidence links and clinician decisions, in one database.

Decision: Database = PostgreSQL 16. Alternatives considered: MongoDB, MySQL. Rationale given: stores FHIR R4 bundles as JSONB to keep their native shape while relational tables carry timeline order, 100%-traceable evidence-to-source links, and clinician decisions; one database covers both the document and structured sides and keeps the small cohort fast to sort by risk and drill into. Status: approved stack.

**Related:** ARCH-COMP-POSTGRES

### ARCH-TECH-CLOUD · approved · source: architecture:technology_decision:Cloud

AWS was approved over Google Cloud and Azure to host the SPAs, FastAPI engine and PostgreSQL, with S3 as the natural store for supplied FHIR/claims files and the static ML artifact, staying US-region for SOC 2/HITRUST headroom.

Decision: Cloud = AWS. Alternatives considered: Google Cloud, Azure. Rationale given: hosts the SPAs, FastAPI engine and PostgreSQL, with S3 as the natural home for supplied FHIR/claims files and the static ML artifact; staying US-region matches the US-only posture and keeps SOC 2/HITRUST compliance options open later without re-platforming. Status: approved stack.

**Related:** ARCH-COMP-S3

### ARCH-DATA-MODEL · approved · source: architecture:entities

The PostgreSQL data model spans authentication/session entities, FHIR and intake storage, extracted signals, scoring outputs with evidence/criteria/workup detail, clinician decisions, sharing, condition packs and pipeline job tracking.

Entities (fields as given): clinician(id, email, password_hash, is_active, created_at); session(token, clinician_id, created_at, last_active_at, expires_at, revoked); invite_link(token, is_valid, expires_at, created_at); persona(id, persona_identifier, label, is_cohort_member, created_at); fhir_resource(id, persona_id, resource_type, resource_json, source_origin, effective_date, created_at); intake_response(id, persona_id, question_key, answer_json, source_origin, created_at); extracted_signal(id, persona_id, source_resource_id, signal_type, value_json, source_text_snippet, created_at); score_result(id, persona_id, tier, model_score, history_reachable, one_line_reason, lowered_by_workup, condition_pack_id, created_at); evidence_item(id, score_result_id, direction, description, source_resource_id, conflicting_label, is_top_evidence); criteria_result(id, score_result_id, criterion_name, met, detail); suggested_workup(id, score_result_id, item, reason); workup_outcome(id, persona_id, clinician_id, result, details_json, created_at); decision(id, persona_id, clinician_id, decision, reason, created_at); share_link(token, persona_id, created_at); condition_pack(id, name, version, config_json, is_active); pipeline_job(id, persona_id, status, current_step, error, created_at).

**Related:** ARCH-COMP-POSTGRES

### ARCH-API-SURFACE · approved · source: architecture:endpoints

The REST API surface covers auth/session, invite-based patient access, ingestion/pipeline status, patient timeline and intake, sharing, clinician worklist/case-summary/scoring, workup outcomes, decisions, odyssey replay and cohort metrics.

Endpoints: POST /auth/login (authenticate clinician, opaque token in body, generic error on failure); POST /auth/logout (revoke current session); GET /invite/{token}/personas (validate invite link, list personas; invalid link -> invalid-link error); POST /ingest (upload/validate FHIR+claims, enqueue pipeline; invalid format rejected, no partial record); GET /ingest/{job_id} (poll pipeline job status/current step); GET /patients (list ingested patients: persona identifier + label); DELETE /patients/{id} (remove patient and all associated records); GET /patients/{id}/timeline (merged date-ordered timeline, per-item source tag, visible gaps); GET /patients/{id}/resources/{resource_id} (underlying source record for an evidence/timeline item); POST /patients/{id}/intake (submit one-question-per-screen intake, tagged 'You told us', added to timeline, no risk score returned); GET /patients/{id}/visit-prep (plain-language visit-prep sheet: timeline, patterns, questions, post-workup update; no risk score or named disease); POST /patients/{id}/share (create shareable link + QR payload); GET /shared/{token} (resolve share token to case summary for authenticated clinician); GET /worklist (risk-sorted paginated worklist, High first, Insufficient history as own state, one-line reason + reachable history per row); GET /patients/{id}/case-summary (tier, top evidence linked to source, evidence for/against, conflicting labels, criteria met/missing, suggested workup with reasons); POST /patients/{id}/score (trigger/re-trigger scoring via pipeline); POST /patients/{id}/workup-outcome (record negative workup outcome -- HLA-B27, CRP, MRI -- lowers tier, updates visit-prep message); POST /patients/{id}/decision (record clinician decision + reason, stored to tune engine); GET /patients/{id}/decision (return previously recorded decision/reason); GET /patients/{id}/odyssey-replay (side-by-side 'what happened' vs 'with the copilot', lead time gained, cross-provider facts); GET /cohort/metrics (lead-time and flag-traceability metrics over scored labeled cohort).

**Related:** ARCH-COMP-API

### ARCH-DEPLOYMENT-TOPOLOGY · approved · source: architecture:deployment_nodes

Deployment targets AWS, US region: two S3-hosted static React SPAs reading VITE_API_BASE_URL, a Uvicorn/FastAPI API service and an RQ worker on Python 3.12/ECS or EC2, PostgreSQL 16 on RDS or container, a Redis 7 container, and an S3 bucket for files/artifacts/exports.

Nodes: Patient SPA -- React 19 static SPA via S3 static hosting, static assets, reads VITE_API_BASE_URL. Clinician SPA -- React 19 static SPA via S3 static hosting, static assets, reads VITE_API_BASE_URL. API Service -- FastAPI 0.115 on Uvicorn, containerized on ECS/EC2, Python 3.12. Pipeline Worker -- RQ worker container on the same FastAPI codebase, Python 3.12. PostgreSQL -- PostgreSQL 16, RDS or container, US region. Redis -- Redis 7 cache + queue, redis:7-alpine container. Amazon S3 -- managed bucket, US region, for FHIR/claims files, ML artifact, and exports.

**Related:** ARCH-COMP-PATIENT-WEB, ARCH-COMP-CLINICIAN-WEB, ARCH-COMP-API, ARCH-COMP-PIPELINE-WORKER, ARCH-COMP-POSTGRES, ARCH-COMP-REDIS, ARCH-COMP-S3
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start building-blocks -->
## Building Block View

| ID | Name | Technology | Responsibility | Depends on |
|---|---|---|---|---|
| patient_web | Patient Web App | React 19 | Mobile-responsive SPA for invite-link persona selection, merged timeline, one-question-per-screen intake, body map, and QR-shareable visit-prep sheet. Never shows a risk score or named disease. | api |
| clinician_web | Clinician Web App | React 19 | Data-dense SPA for authenticated login, risk-sorted worklist, one-page case summary with one-click drill-down, decision capture, odyssey replay and cohort metrics. | api |
| api | FastAPI Backend | FastAPI 0.115 (Python) | REST API for auth/sessions, ingestion, timeline, intake, visit-prep, sharing, worklist, case summary, scoring triggers and decision capture. Enforces Bearer-token auth and persona data isolation. | postgres, redis, s3, pipeline_worker, scoring_engine, llm_extractor |
| pipeline_worker | Ingestion & Scoring Pipeline Worker | Python (RQ worker on FastAPI 0.115 codebase) | Consumes the Redis queue to run the multi-step per-patient pipeline: unify records, LLM-extract signals, apply condition-pack rules and score the model, tracking progress for the UI and keeping the 60-second run smooth. | postgres, redis, s3, scoring_engine, llm_extractor |
| scoring_engine | Rules + Model Scoring Engine | Python (scikit-learn inference + config-driven rules) | Transparent ASAS/SPARTAN rules engine driven by a config-based condition pack plus static ML inference; produces a tier (High/Moderate/Low/Insufficient history) with evidence for/against, conflicting labels, criteria met/missing and suggested workup, every flag linked to source. | postgres, s3 |
| llm_extractor | LLM Signal Extractor | Python (Anthropic SDK) | Calls Anthropic Claude over DiagnosticReport/DocumentReference free text to extract axSpA signals (sacroiliitis wording, inflammatory back pain), linking each to its source text. Processes report text only, no imaging pixels; reports a missing credential clearly. | postgres, redis |
| postgres | PostgreSQL Database | PostgreSQL 16 | Stores FHIR R4 bundles as JSONB plus relational tables for personas, timeline, extracted signals, scores, evidence-to-source links, decisions, sessions and condition packs. | — |
| redis | Redis Cache & Queue | Redis 7 (redis:7-alpine) | Caches per-report LLM extraction results for deterministic instant replay and backs the background ingestion/scoring job queue. | — |
| s3 | Amazon S3 Storage | Amazon S3 | Stores and versions supplied synthetic FHIR R4 bundles, claims files, the externally-trained static ML model artifact, and case/referral exports. | — |

```mermaid
graph TD
  c_patient_web["Patient Web App"]
  c_clinician_web["Clinician Web App"]
  c_api["FastAPI Backend"]
  c_pipeline_worker["Ingestion & Scoring Pipeline Worker"]
  c_scoring_engine["Rules + Model Scoring Engine"]
  c_llm_extractor["LLM Signal Extractor"]
  c_postgres["PostgreSQL Database"]
  c_redis["Redis Cache & Queue"]
  c_s3["Amazon S3 Storage"]
  c_patient_web --> c_api
  c_clinician_web --> c_api
  c_api --> c_postgres
  c_api --> c_redis
  c_api --> c_s3
  c_api --> c_pipeline_worker
  c_api --> c_scoring_engine
  c_api --> c_llm_extractor
  c_pipeline_worker --> c_postgres
  c_pipeline_worker --> c_redis
  c_pipeline_worker --> c_s3
  c_pipeline_worker --> c_scoring_engine
  c_pipeline_worker --> c_llm_extractor
  c_scoring_engine --> c_postgres
  c_scoring_engine --> c_s3
  c_llm_extractor --> c_postgres
  c_llm_extractor --> c_redis
```
<!-- sdlc:auto:end building-blocks -->

<!-- sdlc:auto:start runtime -->
## Runtime View

### Clinician login and session enforcement

Clinician signs in with email/password; backend verifies the bcrypt hash, creates a server-side session and returns an opaque token in the response body. The SPA stores it and sends Authorization: Bearer <token> on every call. Sessions expire after configured inactivity and are revoked on sign-out or account deactivation. Failed sign-in returns a generic error.

- **Components:** clinician_web, api, postgres
- **Modules:** auth_router, session_service, password_hasher
- **Key functions:** login(email, password), verify_password(password, hash), create_session(clinician_id), validate_session(token), revoke_session(token)

```mermaid
sequenceDiagram
  participant C as Clinician SPA
  participant A as FastAPI
  participant DB as PostgreSQL
  C->>A: POST /auth/login email, password
  A->>DB: load clinician by email
  A->>A: verify bcrypt hash
  alt invalid or unknown
    A-->>C: 401 generic error, no account disclosure
  else valid and active
    A->>DB: insert session with opaque token
    A-->>C: 200 token in body
    C->>A: GET /worklist with Bearer token
    A->>DB: validate session not expired or revoked
    A-->>C: risk-sorted worklist
  end
```

### Ingest-to-summary pipeline under 60 seconds

Operator uploads a supplied persona FHIR bundle and claims file. The API validates FHIR R4, stores a known dataset reference in S3 and enqueues a pipeline job. The worker unifies records into the canonical model, runs LLM extraction (cache-first for deterministic replay), applies the condition-pack rules, scores the model and persists the case summary — all within the 60-second window with progress tracked.

- **Components:** clinician_web, api, pipeline_worker, llm_extractor, scoring_engine, postgres, redis, s3
- **Modules:** ingest_router, fhir_validator, pipeline_job, extraction_service, scoring_service
- **Key functions:** ingest_persona(file), validate_fhir_r4(bundle), enqueue_pipeline(persona_id), run_pipeline(persona_id), get_job_status(job_id)

```mermaid
sequenceDiagram
  participant O as Operator SPA
  participant A as FastAPI
  participant Q as Redis Queue
  participant W as Pipeline Worker
  participant L as LLM Extractor
  participant S as Scoring Engine
  participant DB as PostgreSQL
  O->>A: POST /ingest bundle, claims
  A->>A: validate FHIR R4 - reject leaves no partial record
  A->>DB: store canonical resources with source origin
  A->>Q: enqueue pipeline job
  A-->>O: 202 job_id
  W->>Q: pick up job
  W->>L: extract signals from report text
  L->>DB: persist signals linked to source
  W->>S: apply rules and score model
  S->>DB: persist tier, evidence, criteria, workup
  O->>A: GET /ingest/job_id status
  A-->>O: completed - case summary ready
```

### Rules + model scoring with evidence and traceability

The scoring engine loads the active axSpA condition pack config, evaluates ASAS/SPARTAN criteria against the unified timeline and extracted signals, runs the static model for inference, and produces exactly one tier. It assembles evidence for/against, names conflicting labels, lists criteria met/missing and a suggested workup, linking 100% of flags to their source record. Insufficient reachable data yields 'Insufficient history', never 'Low'.

- **Components:** scoring_engine, postgres, s3
- **Modules:** condition_pack_loader, rules_evaluator, model_inference, evidence_builder
- **Key functions:** load_condition_pack(name), evaluate_criteria(patient, pack), infer(model_artifact, features), resolve_tier(rules_result, model_score), build_evidence(result)

```mermaid
sequenceDiagram
  participant W as Pipeline Worker
  participant S as Scoring Engine
  participant S3 as S3
  participant DB as PostgreSQL
  W->>S: score persona_id
  S->>DB: load canonical resources and signals
  S->>DB: load active condition pack config
  S->>S3: load static model artifact
  S->>S: evaluate ASAS/SPARTAN criteria
  S->>S: model inference only - no training
  S->>S: resolve tier and build evidence for/against
  S->>DB: persist score, evidence linked to source, criteria, workup
  S-->>W: tier and case summary stored
```

### LLM signal extraction from report text

For each DiagnosticReport/DocumentReference with free text, the extractor checks the Redis cache keyed by report content; on a miss it calls Anthropic Claude to pull sacroiliitis wording and inflammatory-back-pain signals, caches the result for deterministic replay, and links each signal to its source text. Only text is processed. If no API credential is configured it reports the missing credential clearly rather than failing silently.

- **Components:** llm_extractor, redis, postgres
- **Modules:** extraction_service, claude_client, extraction_cache
- **Key functions:** extract_signals(report_text), cache_key(report_text), require_credential(), link_signal_to_source(signal, resource_id)

```mermaid
sequenceDiagram
  participant W as Pipeline Worker
  participant L as LLM Extractor
  participant R as Redis Cache
  participant CL as Anthropic Claude
  participant DB as PostgreSQL
  W->>L: extract report_id
  L->>L: require ANTHROPIC_API_KEY or report missing credential
  L->>R: lookup cached extraction
  alt cache hit
    R-->>L: cached signals - instant replay
  else cache miss
    L->>CL: send report text only, no pixels
    CL-->>L: extracted signals
    L->>R: cache result
  end
  L->>DB: persist signals linked to source text
```
<!-- sdlc:auto:end runtime -->

<!-- sdlc:auto:start deployment-view -->
## Deployment View

| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| Patient SPA | React 19 static SPA (S3 static hosting) | Static assets, reads VITE_API_BASE_URL | Single demo instance | dev |
| Clinician SPA | React 19 static SPA (S3 static hosting) | Static assets, reads VITE_API_BASE_URL | Single demo instance | dev |
| API Service | FastAPI 0.115 (Uvicorn container on ECS/EC2) | Python 3.12 | Single container (PoC scale) | dev |
| Pipeline Worker | RQ worker container (same FastAPI codebase) | Python 3.12 | 1-2 workers for the 60s pipeline | dev |
| PostgreSQL | PostgreSQL 16 (RDS or container, US region) | PostgreSQL 16 | Single instance | dev |
| Redis | Redis 7 cache + queue (redis:7-alpine container) | Redis 7 | Single instance | dev |
| Amazon S3 | S3 bucket for FHIR/claims files, ML artifact, exports | Managed, US region | Managed | dev |

| Source | Target | Protocol |
|---|---|---|
| Patient SPA | API Service | HTTPS (Bearer/invite token) |
| Clinician SPA | API Service | HTTPS (Bearer token) |
| API Service | PostgreSQL | TLS (psycopg) |
| API Service | Redis | TLS (enqueue + cache) |
| API Service | Amazon S3 | HTTPS (boto3) |
| Pipeline Worker | Redis | TLS (consume queue + cache) |
| Pipeline Worker | PostgreSQL | TLS (psycopg) |
| Pipeline Worker | Amazon S3 | HTTPS (load model artifact) |

```mermaid
graph LR
  n_Patient_SPA["Patient SPA<br/>React 19 static SPA (S3 static hosting)"]
  n_Clinician_SPA["Clinician SPA<br/>React 19 static SPA (S3 static hosting)"]
  n_API_Service["API Service<br/>FastAPI 0.115 (Uvicorn container on ECS/EC2)"]
  n_Pipeline_Worker["Pipeline Worker<br/>RQ worker container (same FastAPI codebase)"]
  n_PostgreSQL["PostgreSQL<br/>PostgreSQL 16 (RDS or container, US region)"]
  n_Redis["Redis<br/>Redis 7 cache + queue (redis:7-alpine container)"]
  n_Amazon_S3["Amazon S3<br/>S3 bucket for FHIR/claims files, ML artifact, exports"]
  n_Patient_SPA -->|"HTTPS (Bearer/invite token)"| n_API_Service
  n_Clinician_SPA -->|"HTTPS (Bearer token)"| n_API_Service
  n_API_Service -->|"TLS (psycopg)"| n_PostgreSQL
  n_API_Service -->|"TLS (enqueue + cache)"| n_Redis
  n_API_Service -->|"HTTPS (boto3)"| n_Amazon_S3
  n_Pipeline_Worker -->|"TLS (consume queue + cache)"| n_Redis
  n_Pipeline_Worker -->|"TLS (psycopg)"| n_PostgreSQL
  n_Pipeline_Worker -->|"HTTPS (load model artifact)"| n_Amazon_S3
```
<!-- sdlc:auto:end deployment-view -->

<!-- sdlc:auto:start decisions -->
## Architecture Decisions

| Layer | Choice | ADR |
|---|---|---|
| Frontend | React 19 | [ADR-0001](adr/frontend.md) |
| Backend | FastAPI 0.115 | [ADR-0002](adr/backend.md) |
| Database | PostgreSQL 16 | [ADR-0003](adr/database.md) |
| Cloud | AWS | [ADR-0004](adr/cloud.md) |
<!-- sdlc:auto:end decisions -->

<!-- sdlc:auto:start links -->
## Related Documents

- [Data Model](data-model.md)
- [API Specification](api/openapi.yaml)
- [Architecture Decision Records](adr/README.md)
<!-- sdlc:auto:end links -->
