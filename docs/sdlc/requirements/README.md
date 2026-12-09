# Product Requirements

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Summary

### REQ-STACK · approved · source: requirements:technology-stack

Product-owner-approved stack: FastAPI backend, AWS cloud, PostgreSQL 16 database, React 19 frontend. All four were specified exactly and are not to be substituted.

- Backend: FastAPI 0.115 -- keeps the ML inference artifact, ASAS/SPARTAN rules engine, pluggable condition pack and LLM calls in one Python stack; async handling supports several LLM calls per patient inside the under-60-second window.
- Cloud: AWS -- PoC targeting a live demo for investors/clinical advisors on synthetic data at hero-persona-plus-test-cohort scale, not production volume; hosts web apps, FastAPI engine and Postgres; S3 holds supplied FHIR/claims files and the static ML artifact; US-region keeps SOC 2/HITRUST open later without re-platforming.
- Database: PostgreSQL 16 -- stores FHIR bundles as JSONB (native shape) plus relational tables for timeline, evidence-to-source links and clinician agree/disagree feedback; one database covers document and structured sides for a small, fast-to-sort cohort.
- Frontend: React 19 -- builds both the mobile-responsive patient app (merged timeline, one-question intake, body map, QR-shareable visit-prep sheet) and the data-dense clinician app (risk worklist, case summary, drill-down, decision capture) plus the odyssey replay, from one codebase and component library.

### REQ-SERVICES · approved · source: requirements:services

Four approved runtime services support AI extraction, file storage, caching and background processing, with required API keys enumerated.

- AI provider: Anthropic (Claude), SaaS, env ANTHROPIC_API_KEY.
- File storage: Amazon S3, SaaS, env AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION, S3_BUCKET -- stores/versions supplied synthetic FHIR bundles, claims files and the externally-trained ML model artifact; hosts case/referral exports.
- Cache: Redis (container redis:7-alpine) -- caches per-report LLM text-extraction results so a persona run once replays instantly and deterministically for repeated investor demos, supporting the under-60-second target.
- Queue: Redis as a queue (container redis:7-alpine) -- runs the multi-step ingest pipeline (unify records, LLM extraction, rules engine, model scoring) as a tracked background job so the UI shows progress without blocking.
- Required API keys overall: ANTHROPIC_API_KEY, AWS_ACCESS_KEY_ID, AWS_REGION, AWS_SECRET_ACCESS_KEY, REDIS_URL, S3_BUCKET.

### REQ-SCOPE · approved · source: requirements:scope

Delivery scope is lightweight; scope covers authentication, project structure, dashboard, CRUD screens, REST APIs, database integration and basic documentation. Three capabilities are explicitly excluded.

In scope: Authentication; Basic Project Structure; Dashboard; CRUD Screens; REST APIs; Database Integration; Basic Documentation.
Out of scope -- not to be designed or built: in-app model training/retraining on the synthetic cohort; a synthetic-data generator that creates patients and the labeled cohort inside the product; native mobile apps (iOS/Android).

### REQ-FEAT-001 · approved · source: requirements:feature-group:Sign-in & access

Covers clinician authentication, session lifecycle, and the patient's persona-selection entry path (no real login).

- Clinician web login: sign in with email/password, land on risk-sorted worklist; wrong password shows an error that does not reveal whether the email exists.
- Session expiry and sign-out: session ends on sign-out, is treated as expired after a configured inactivity period, returning to sign-in; a session for an administrator-deactivated account is rejected.
- Patient persona selection: patient opens an invite link and chooses a synthetic persona to enter the patient app, no real portal or insurer login; an invalid or missing link tells the user it is not valid and blocks persona selection.

**Related:** NFR-004, NFR-005, NFR-006, NFR-007

### REQ-FEAT-002 · approved · source: requirements:feature-group:Data ingestion & management

Covers loading supplied synthetic FHIR/claims data into a canonical FHIR R4 model with source tagging, and operator tools to browse/remove ingested patients.

- Ingest synthetic records and claims: load supplied synthetic FHIR R4 bundles and claims files so each persona's encounters, conditions, observations, medication requests, procedures, diagnostic reports and document references are stored and retrievable; labeled metrics cohort ingested with each patient's label kept for later metrics.
- Canonical FHIR data model: data held in a canonical internal model based on FHIR R4 resource types so the same pipeline can later accept real patient-authorized data; every record keeps its source origin, tagged Record, Insurance claim or You told us.
- Manage ingested patients: operator can list ingested patients with persona identifier and label, open a patient to see stored resources and source tags, and delete a patient so they and their records no longer appear in worklist or timeline.

**Related:** NFR-011, NFR-014, NFR-015

### REQ-FEAT-003 · approved · source: requirements:feature-group:Patient timeline

Covers the merged chronological patient timeline and the clinician drill-down from evidence to the underlying source record.

- Merged chronological timeline: patient sees records and claims from multiple providers merged into one timeline ordered by date, each item showing date and source tag (Record, Insurance claim, You told us); gaps or missing stretches of history are shown rather than hidden.
- Drill from summary to source: clinician clicks an evidence item in the case summary to jump to the matching timeline item showing its date and source; opening a timeline item reveals the underlying source record it was derived from.

**Related:** NFR-008

### REQ-FEAT-004 · approved · source: requirements:feature-group:Symptom intake

Covers the one-question-per-screen patient intake and its boundary against showing risk information.

- One-question symptom intake: short, one-question-per-screen intake covering stiffness, night pain, NSAID response, family history and a body map, each with a plain 'why we ask' explanation; answers retained as the patient advances and, on completion, stored as patient-reported data tagged 'You told us' and added to the timeline.
- Patient boundary on intake: no risk score, risk tier or named likely disease appears anywhere in the patient intake experience, keeping the patient side within the FDA non-device CDS boundary.

**Related:** NFR-002, NFR-009

### REQ-FEAT-005 · approved · source: requirements:feature-group:Visit prep & sharing

Covers the plain-language visit-prep sheet, sharing it via link/QR, and the non-alarming post-workup update.

- Plain-language visit-prep sheet: after intake, patient receives a visit-prep summary with timeline in plain language, patterns worth raising and suggested questions to ask; no risk score, risk tier or named likely disease.
- Share case via link or QR: patient can share their case through a shareable link and QR code; an authenticated clinician opening the link or scanning the code reaches that persona's case summary.
- Post-workup patient update: when a clinician records a negative workup outcome, the patient's updated visit-prep summary shows a plain, non-alarming statement of what was ruled out, with no risk score or named disease.

**Related:** NFR-009

### REQ-FEAT-006 · approved · source: requirements:feature-group:Scoring & signals

Covers the ASAS/SPARTAN-plus-model risk tiering, evidence for/against, look-alike and insufficient-history handling, negative-workup capture, the seven scripted journeys, the pluggable condition pack, and LLM-based signal extraction from report text.

- Rules-plus-model risk tier: engine combines ASAS/SPARTAN rules with the pre-trained model (loaded for inference only) to produce exactly one tier of High, Moderate, Low or Insufficient history, listing criteria met and missing.
- Evidence for and against: scored patient shows evidence for and a separate list against the axSpA flag, names any conflicting record label (e.g. fibromyalgia, anxiety) with why it may not fully explain the findings; every flag/evidence item links to its source record.
- Look-alike handling: look-alike cases output a tier no higher than Moderate, list counter-evidence and name an alternative (e.g. osteitis condensans ilii, fibromyalgia) so a mimic is not flagged High.
- Insufficient-history tier: too-little-data patients shown as 'Insufficient history', never 'Low', with a clear 'what we need' list of missing data.
- Negative-workup outcome capture: clinician records that HLA-B27/CRP/MRI came back negative for a previously flagged patient; outcome captured, risk tier lowered, and the patient's visit-prep update reflects the non-alarming ruled-out message.
- Seven scripted journeys: engine correctly handles all seven hero journeys, including flagging the strong-signal persona High at least two years before simulated diagnosis, and flagging weak/side-door personas with misleading labels named and uveitis cited where relevant.
- Pluggable condition pack: condition-specific rules, signals and criteria are config-driven so a new condition configuration can load without core code changes.
- Extract signals from report text: LLM extracts axSpA-relevant signals (sacroiliitis wording, inflammatory back pain) from imaging-report and clinical-note free text, linking each back to its source text; only report text is processed, no imaging pixels read.

**Related:** NFR-001, NFR-009, NFR-010, NFR-012, NFR-013, NFR-016, NFR-017

### REQ-FEAT-007 · approved · source: requirements:feature-group:Clinician worklist & case

Covers the clinician's risk-sorted worklist landing screen, the one-page case summary, suggested workup, and decision capture.

- Risk-sorted worklist: landing screen lists scored patients sorted by risk tier, High first, Insufficient history as its own state, each row with a one-line reason and reachable-history indication; long worklist paginated with a fixed page size; selecting a row opens the case summary.
- One-page case summary: top card shows risk tier and top evidence items linked to source; shows evidence for/against, conflicting labels named, and ASAS/SPARTAN criteria met and missing.
- Suggested workup with reasoning: lists suggested workup (CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral) each with a short reason; suggestions only, no ordering, scheduling, treatment or billing action.
- Decision capture: clinician records agree/disagree/need-more-info with a reason, stored against the case to tune the engine; reopening a case shows the earlier decision and reason.

**Related:** NFR-003, NFR-010

### REQ-FEAT-008 · approved · source: requirements:feature-group:Demo & documentation

Covers the odyssey-replay demo view, the single-persona ingest-to-summary demo run, cohort metrics, the shared REST/database backend, and setup documentation.

- Side-by-side odyssey replay: demo viewer opens a replay showing 'what happened' versus 'with the copilot' for a persona, with lead time gained; highlights facts across providers that nobody connected.
- Ingest-to-summary demo run: operator runs a single supplied persona through ingest to produce the clinician case summary for the live demo.
- Cohort metrics view: after the labeled cohort is scored, a demo viewer opens a metrics view showing lead-time and flag-traceability metrics over the cohort.
- REST APIs and database: documented REST endpoints backed by a database serve ingestion, timeline, scoring, worklist, case summary and decision capture so both app sides share one consistent backend, with persisted changes stored in the database.
- Setup and operations documentation: lets a new engineer or operator run both app sides locally, supply the synthetic data and model artifact, and configure the LLM credential using a placeholder such as <your-api-key> with no real credential shown.

**Related:** NFR-001, NFR-007

### NFR-001 · approved · source: requirements:NFR-001

[performance] Ingest-to-summary for one persona must complete in under 60 seconds so the live demo lands.

Target: under 60 seconds per patient, from ingest to the finished clinician case summary.

### NFR-002 · approved · source: requirements:NFR-002

[usability] The patient symptom intake must be short enough to finish in under 10 minutes.

Target: under 10 minutes.

### NFR-003 · approved · source: requirements:NFR-003

[usability] The one-page case summary must put the point in the top card with detail one click away so a clinician can review in under 2 minutes.

Target: under 2 minutes per case during a short visit.

### NFR-004 · approved · source: requirements:NFR-004

[security] Clinician passwords must be stored as a hash and never as readable text.

Applies to clinician account creation and storage.

### NFR-005 · approved · source: requirements:NFR-005

[security] Clinician sessions must end on sign-out, expire after configured inactivity, and be rejected if the account is administrator-deactivated.

Prevents a left-open, shared or deactivated account from reaching patient data.

### NFR-006 · approved · source: requirements:NFR-006

[security] A failed sign-in must show an error that does not reveal whether the email address belongs to a registered account.

Applies to the clinician sign-in error message.

### NFR-007 · approved · source: requirements:NFR-007

[security] Requests to protected clinician endpoints must be rejected when the caller is not authenticated.

Applies to all protected clinician REST endpoints.

### NFR-008 · approved · source: requirements:NFR-008

[privacy] When a demo user selects a synthetic persona, the patient experience must show only that persona's data.

No cross-persona data leakage in the patient app.

### NFR-009 · approved · source: requirements:NFR-009

[compliance] No risk score, risk tier or named likely disease may appear anywhere in the patient experience.

HIPAA/FDA-adjacent note: this is traceability for a human to confirm, not legal advice. Keeps the product within the FDA non-device CDS boundary -- applies to intake, visit-prep sheet and post-workup update; risk score is shown only on the clinician side.

### NFR-010 · approved · source: requirements:NFR-010

[compliance] The suggested workup must present suggestions only and perform no ordering, scheduling, treatment or billing action.

Keeps the product out of making a diagnosis or taking clinical action. For a human to confirm, not legal advice.

### NFR-011 · approved · source: requirements:NFR-011

[privacy] The product runs entirely on supplied synthetic FHIR and claims data with no real patient data, PHI or live EHR/payer connections.

No real PHI is processed anywhere in the PoC.

### NFR-012 · approved · source: requirements:NFR-012

[compliance] Every flag and evidence item must link to the specific source record it came from, for 100% of flags.

Target: 100% of flags linked to source. Supports trust and future CDS eligibility; for a human to confirm, not legal advice.

### NFR-013 · approved · source: requirements:NFR-013

[maintainability] Condition-specific detection logic must be a configuration-driven condition pack.

A new condition can be loaded without changes to core application code.

### NFR-014 · approved · source: requirements:NFR-014

[maintainability] Patient data must be held in a canonical model based on FHIR R4 resource types.

So the same ingestion pipeline can later accept real patient-authorized data without a rebuild.

### NFR-015 · approved · source: requirements:NFR-015

[availability] Ingestion of a file that is not valid FHIR R4 or claims format must be rejected with an identifying error and leave no partial record.

No inconsistent-state records on failed ingestion.

### NFR-016 · approved · source: requirements:NFR-016

[maintainability] When no LLM API credential is configured and signal extraction is attempted, the system must report the missing credential clearly and not fail silently.

Applies to the Anthropic Claude extraction calls.

### NFR-017 · approved · source: requirements:NFR-017

[privacy] Signal extraction must process only report and note text and must never read imaging pixels.

Applies to the LLM-based extraction over DiagnosticReport/DocumentReference text.

### NFR-018 · approved · source: requirements:NFR-018

[compatibility] The patient experience must be delivered as a mobile-responsive web app, not a native iOS/Android app.

Patients use it on a phone via the browser.

### NFR-019 · approved · source: requirements:NFR-019

[scalability] (Accepted risk) No production-scale load testing is performed; scope is the supplied hero personas plus a labeled test cohort.

Accepted risk, not production patient volumes or concurrent-user testing.

### NFR-020 · approved · source: requirements:NFR-020

[compliance] (Accepted risk) The PoC does not pursue SOC 2 or HITRUST certification; posture is US-only, and the design should not block certification later.

For a human to confirm during any later compliance push; not legal advice.
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start summary -->
**Requirements version:** v1  
**Delivery scope:** lightweight  
**Approved:** 2026-12-09

**Capabilities in scope:** Authentication, Basic Project Structure, Dashboard, CRUD Screens, REST APIs, Database Integration, Basic Documentation

**Approved technology stack:**

| Layer | Choice | Rationale |
|---|---|---|
| backend | FastAPI | The heart of this product is Python work: loading the externally-trained ML model as a static inference artifact, running the ASAS/SPARTAN rules engine and the pluggable 'condition pack', and calling an LLM to pull sacroiliitis wording and inflammatory-back-pain signals from report text. FastAPI keeps all of that in one language with the model that produced it — no bridge to a different stack — and its async handling helps run several LLM calls per patient inside the under-60-second window. |
| cloud | AWS | This is a PoC aimed at a convincing near-term live demo for investors and clinical advisors, on synthetic data at hero-persona-plus-test-cohort scale — not production patient volume. AWS is the default and comfortably hosts the web apps, the FastAPI engine and Postgres, and its S3 storage is the natural home for the supplied FHIR/claims files and the static ML artifact. Staying US-region matches your US-only posture and keeps SOC 2/HITRUST open later without re-platforming. |
| database | PostgreSQL | Your canonical internal model is FHIR R4 resources (Patient, Encounter, Observation, DiagnosticReport, etc.) plus claims, extracted signals and clinician decision capture. PostgreSQL stores the FHIR bundles as JSONB so you keep their native shape, while giving you tables and relationships for the timeline, the evidence-to-source links (every flag traceable) and the agree/disagree feedback you store to tune the engine. One database covers both the document and structured sides, keeping the small cohort fast to sort by risk and drill into. |
| frontend | React | Your product is two front-ends sharing one data story: a mobile-responsive patient app (merged timeline, one-question-per-screen intake, body map, QR-shareable visit-prep sheet) and a data-dense clinician app (risk worklist, one-page case summary, one-click drill-down, decision capture), plus a polished 'odyssey replay'. React is the default and builds both from one codebase and component library, so the same timeline and evidence pieces render identically on each side. |
<!-- sdlc:auto:end summary -->

<!-- sdlc:auto:start epics -->
## EPIC-001: Authentication and Access

Clinician access is a standard authenticated web login; patient access in the demo is persona selection via an invite link (no real portal/insurer OAuth). Sessions are protected and end when expected, and passwords are stored hashed. Assumption: real health-portal/insurer OAuth is a later production phase, not this PoC. Assumption: US-only regulatory context; no SOC 2/HITRUST certification in the PoC, but the design should not block it later.

### US-001: Clinician web login

**Priority:** critical

> As a clinician (PCP or rheumatologist), I want to sign in to the clinician web app with my credentials, so that only authorised clinicians can see risk scores and case summaries.

| ID | Given | When | Then |
|---|---|---|---|
| AC-001 | I am a registered clinician on the sign-in page | I submit my correct email and password | I am signed in and taken to my risk-sorted worklist |
| AC-002 | I am on the sign-in page | I submit an incorrect password | I am not signed in and I see an error that does not reveal whether the email exists |
| AC-003 | a clinician account is being created | the password is stored | it is stored as a hash, never as readable text |

### US-002: Session expiry and sign-out

**Priority:** high

> As a clinician, I want my session to expire after inactivity and to end when I sign out, so that a left-open or shared device does not leak patient data.

| ID | Given | When | Then |
|---|---|---|---|
| AC-004 | I am signed in | I click sign out | my session ends and I must sign in again to reach any clinician screen |
| AC-005 | I am signed in and have been inactive beyond the configured session lifetime | I next request a protected screen | my session is treated as expired and I am returned to the sign-in page |
| AC-006 | a clinician account is deactivated by an administrator | that clinician tries to use an existing session | the session is rejected and access is denied |

### US-003: Patient persona selection via invite link

**Priority:** critical

> As a patient (demo user), I want to open an invite link and select a synthetic persona instead of a real login, so that I can enter the patient app for the demo without any real portal or insurer connection.

| ID | Given | When | Then |
|---|---|---|---|
| AC-007 | I open a valid invite link | the patient app loads | I am shown the list of available synthetic personas to select from |
| AC-008 | I open the patient app | I select a synthetic persona | I enter that persona's patient experience and see only that persona's data |
| AC-009 | I open an invalid or missing invite link | the app loads | I am told the link is not valid and cannot select a persona |

## EPIC-002: Synthetic Data Ingestion and FHIR Data Model

The PoC ingests supplied synthetic FHIR R4 bundles and claims (scripted hero personas plus a labeled metrics cohort) and stores them in a canonical internal model that follows FHIR R4 resource types. Assumption: synthetic FHIR/claims data is produced externally and supplied as files; the PoC contains no data generator. Assumption: cohort/scale is on the order of the described enriched dataset, not production volumes (load testing is out of scope).

### US-004: Ingest supplied synthetic FHIR bundles and claims

**Priority:** critical

> As a demo operator, I want to load the supplied synthetic FHIR R4 bundles and claims files into the app, so that persona and cohort data is available for the timeline, scoring and demo.

| ID | Given | When | Then |
|---|---|---|---|
| AC-010 | a supplied synthetic FHIR R4 bundle and claims file for a persona | I run ingestion for that persona | the patient and their encounters, conditions, observations, medication requests, procedures, diagnostic reports and document references are stored and retrievable |
| AC-011 | the labeled metrics cohort files are supplied | I ingest the cohort | each cohort patient is stored with their label available for later metrics |
| AC-012 | a file that is not valid FHIR R4 or claims format | I attempt to ingest it | ingestion is rejected with an error identifying the problem and no partial record is left in an inconsistent state |

### US-005: Canonical FHIR R4 internal data model

**Priority:** high

> As a engineer, I want patient data held in a canonical model based on FHIR R4 resource types, so that the same ingestion pipes can later accept real patient-authorized data.

| ID | Given | When | Then |
|---|---|---|---|
| AC-013 | an ingested persona | I inspect the stored data model | records are represented using FHIR R4 resource types (Patient, Encounter, Condition, Observation, MedicationRequest, Procedure, DiagnosticReport, DocumentReference) |
| AC-014 | a stored record of any supported type | it is read back | it retains its source origin so it can be tagged as Record, Insurance claim or You told us |

### US-006: Browse and manage ingested patients

**Priority:** medium

> As a demo operator, I want a screen to list, view and remove ingested synthetic patients, so that I can prepare and reset the dataset for a demo.

| ID | Given | When | Then |
|---|---|---|---|
| AC-015 | patients have been ingested | I open the patient management screen | I see a list of ingested patients with persona identifier and label where present |
| AC-016 | a patient in the list | I open that patient | I see their stored resources and source tags |
| AC-017 | a patient in the list | I delete that patient | the patient and their associated records are removed and no longer appear in worklist or timeline |

## EPIC-003: Unified Provenance-Tagged Patient Timeline

Each patient's records, claims, labs, imaging reports, notes and patient-reported symptoms are unified into one chronological timeline, with every item tagged by source (Record / Insurance claim / You told us) so gaps and provenance are obvious. This timeline is shared by the patient app, the clinician case summary and the demo replay.

### US-007: Merged chronological timeline

**Priority:** critical

> As a patient, I want to see my records and claims merged into one chronological timeline, so that I have one organized health story instead of scattered slices.

| ID | Given | When | Then |
|---|---|---|---|
| AC-018 | a persona with records and claims across multiple providers | I open my health story | the items are shown as a single timeline ordered by date |
| AC-019 | the merged timeline | I view any item | it shows its date and a source tag of Record, Insurance claim or You told us |
| AC-020 | a persona with sparse reachable history | I view the timeline | the gaps or missing stretches are visibly indicated rather than hidden |

### US-008: Timeline drill-down to source

**Priority:** high

> As a clinician, I want to drill from the case summary into the timeline and open the underlying source record in one click, so that I can verify any evidence item quickly during a short visit.

| ID | Given | When | Then |
|---|---|---|---|
| AC-021 | a case summary evidence item | I click it | I am taken to the matching timeline item showing its date and source |
| AC-022 | a timeline item | I open it | I see the underlying source record detail it was derived from |

## EPIC-004: Patient Symptom Intake

A ~10-minute, one-question-per-screen symptom intake covering stiffness, night pain, NSAID response, family history and a body map, each with a plain 'why we ask'. Answers are stored as patient-reported data tagged 'You told us' and feed the timeline and scoring. Per the FDA non-device CDS boundary, the intake never shows a risk score or names a likely disease.

### US-009: One-question-per-screen symptom intake

**Priority:** critical

> As a patient, I want to complete a short, one-question-per-screen symptom intake, so that my symptom history is captured without having to retell it from scratch.

| ID | Given | When | Then |
|---|---|---|---|
| AC-023 | I have selected a persona | I start the symptom intake | I am shown one question per screen covering stiffness, night pain, NSAID response, family history and a body map |
| AC-024 | a question screen | I view it | it includes a plain-language 'why we ask' explanation |
| AC-025 | I am part way through the intake | I answer a question and continue | my answers so far are retained and I advance to the next question |
| AC-026 | I complete the intake | I finish the last question | my answers are stored as patient-reported data tagged 'You told us' and added to my timeline |

### US-010: Intake stays within the CDS patient boundary

**Priority:** high

> As a patient, I want the intake to never show a risk score or name a likely disease, so that the patient side stays within the FDA non-device CDS boundary.

| ID | Given | When | Then |
|---|---|---|---|
| AC-027 | I am completing or finishing the intake | any screen is shown | no risk score, risk tier or named likely disease appears anywhere in the patient experience |

## EPIC-005: Patient Visit-Prep Sheet and Sharing

From the same data, the patient receives a plain-language visit-prep summary: their timeline in plain language, patterns worth raising, and suggested questions to ask. It is shareable with a clinician via link or QR code. It never shows a risk score or names a likely disease. It also carries the non-alarming post-workup update for the flagged-then-negative journey.

### US-011: Plain-language visit-prep sheet

**Priority:** critical

> As a patient, I want a plain-language visit-prep summary with patterns worth raising and questions to ask, so that I can make my next clinician visit more productive.

| ID | Given | When | Then |
|---|---|---|---|
| AC-028 | I have completed my intake | I open my visit-prep sheet | I see my timeline described in plain language, patterns worth raising, and suggested questions to ask |
| AC-029 | the visit-prep sheet | I read it | it contains no risk score, risk tier or named likely disease |

### US-012: Share case via link or QR code

**Priority:** high

> As a patient, I want to share my case with a clinician via a link or QR code, so that the clinician starts from my evidence rather than from zero.

| ID | Given | When | Then |
|---|---|---|---|
| AC-030 | my visit-prep sheet is ready | I choose to share | I am given a shareable link and a QR code for the case |
| AC-031 | a clinician opens the shared link or scans the QR code | they are authenticated | they reach the case summary for my persona |

### US-013: Non-alarming post-workup patient update

**Priority:** medium

> As a patient whose workup came back negative, I want a clear, non-alarming update telling me plainly what was ruled out, so that a lowered flag does not read as alarming or as a verdict.

| ID | Given | When | Then |
|---|---|---|---|
| AC-032 | a clinician has recorded a negative workup outcome for my case | I view my updated visit-prep summary | I see a plain, non-alarming statement of what was ruled out with no risk score or named disease |

## EPIC-006: Scoring Engine and Condition Pack

The clinician-side risk tier is produced by a transparent ASAS/SPARTAN rules engine plus a machine-learning model trained offline and loaded as a static inference artifact. It must correctly handle all seven scripted journeys and produce risk tiers High/Moderate/Low/Insufficient history, with evidence for and against and conflicting record labels named, and 100% of flags linked to source. Condition logic is a pluggable 'condition pack'. Assumptions: the trained ML model artifact is supplied externally and loaded for inference only (no in-app training/retraining); evidence output is confined to the clinician side.

### US-014: Rules-plus-model risk tier

**Priority:** critical

> As a clinician, I want a risk tier produced by the ASAS/SPARTAN rules engine combined with the pre-trained model, so that I get a transparent, defensible risk assessment.

| ID | Given | When | Then |
|---|---|---|---|
| AC-033 | an ingested patient with intake complete | the engine scores them | it produces exactly one of the tiers High, Moderate, Low or Insufficient history |
| AC-034 | the supplied static model artifact is loaded | scoring runs | the model is used for inference only and the app performs no training or retraining |
| AC-035 | a scored patient | I view the result | the ASAS/SPARTAN criteria that are met and missing are listed |

### US-015: Evidence for and against with conflicting labels

**Priority:** critical

> As a clinician, I want evidence for and evidence against the flag, with conflicting record labels named, so that I can trust a flag and recognise look-alikes.

| ID | Given | When | Then |
|---|---|---|---|
| AC-036 | a scored patient | I view the result | I see a list of evidence for and a separate list of evidence against the axSpA flag |
| AC-037 | a patient whose record carries a conflicting label (e.g. fibromyalgia or anxiety) | I view the result | the conflicting label is named alongside why it may not fully explain the findings |
| AC-038 | any flag or evidence item | I inspect it | it is linked to the specific source record it came from, for 100% of flags |

### US-016: Look-alike handling with named alternative

**Priority:** high

> As a clinician, I want look-alike cases to output 'looks like it, isn't' with counter-evidence and a named alternative, so that the tool is trusted to avoid false-High flags.

| ID | Given | When | Then |
|---|---|---|---|
| AC-039 | the osteitis condensans ilii look-alike persona (hero-03) | the engine scores them | the tier is Moderate or Low, counter-evidence is listed, and an alternative is named |
| AC-040 | the fibromyalgia look-alike persona (hero-06) | the engine scores them | the tier is no higher than Moderate and the counter-evidence is listed |

### US-017: Insufficient-history tier, never false reassurance

**Priority:** high

> As a clinician, I want patients with too little reachable data shown as 'Insufficient history', never 'Low', so that the tool never gives false reassurance.

| ID | Given | When | Then |
|---|---|---|---|
| AC-041 | the insufficient-history persona (hero-05) | the engine scores them | the tier is 'Insufficient history' and never 'Low' |
| AC-042 | an Insufficient history result | I view it | I see a clear 'what we need' list of the missing data |

### US-018: Flagged-then-negative-workup outcome capture

**Priority:** medium

> As a clinician, I want to record a negative workup outcome and have the tier lowered, so that the record reflects what was ruled out.

| ID | Given | When | Then |
|---|---|---|---|
| AC-043 | a previously flagged patient | I record that the workup (HLA-B27, CRP, MRI) came back negative | the outcome is captured and the risk tier is lowered |
| AC-044 | the outcome has been captured | the patient's visit-prep update is generated | it reflects the non-alarming ruled-out message |

### US-019: All seven scripted journeys pass

**Priority:** high

> As a demo operator, I want the engine to correctly handle all seven scripted hero journeys, so that the demo is credible across strong, weak, look-alike, side-door, insufficient and post-workup cases.

| ID | Given | When | Then |
|---|---|---|---|
| AC-045 | the strong-signal persona (hero-01) | scored on their timeline | they are flagged High at least two years before their simulated diagnosis date |
| AC-046 | the weak/atypical persona (hero-02) | scored | they are flagged Moderate or High despite misleading labels, which are named |
| AC-047 | the side-door persona (hero-04) | their intake is completed | they are flagged and uveitis is cited as top evidence |

### US-020: Pluggable condition pack

**Priority:** medium

> As a engineer, I want the condition-specific detection logic implemented as a configuration-driven condition pack, so that a second condition is a config job rather than a rebuild.

| ID | Given | When | Then |
|---|---|---|---|
| AC-048 | the axSpA condition pack configuration | the engine loads | the axSpA rules, signals and criteria are driven by that pack's configuration |
| AC-049 | the condition-pack structure | a new condition configuration is supplied | the engine can load it without changes to core application code |

## EPIC-007: Clinician Risk-Sorted Worklist

A clinician dashboard listing patients sorted by risk tier, each with a one-line reason and how much history is reachable, so the clinician can triage. The worklist is the clinician's landing screen after sign-in.

### US-021: Risk-sorted worklist dashboard

**Priority:** critical

> As a clinician, I want a worklist of patients sorted by risk tier, so that I can focus first on the patients most likely to need action.

| ID | Given | When | Then |
|---|---|---|---|
| AC-050 | I am signed in and patients have been scored | I open my worklist | patients are listed sorted by risk tier with High first and Insufficient history shown as its own state |
| AC-051 | a patient row in the worklist | I read it | it shows a one-line reason for the tier and an indication of how much history is reachable |
| AC-052 | a patient row | I select it | I open that patient's one-page case summary |
| AC-053 | a long worklist | it is displayed | results are paginated showing a fixed number of patients per page |

## EPIC-008: Clinician Case Summary and Decision Capture

A one-page case summary showing risk tier, top evidence each linked to source, evidence for and against with conflicting labels named, ASAS/SPARTAN criteria met/missing, and a suggested workup with reasoning (CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral). The clinician records a decision (agree/disagree/need more info) with a reason, stored to tune the engine. It is explicitly not a diagnosis tool and does not order, schedule, treat or bill.

### US-022: One-page case summary

**Priority:** critical

> As a clinician, I want a one-page case summary with the point in the top card and detail one click away, so that I can grasp the case within a short visit.

| ID | Given | When | Then |
|---|---|---|---|
| AC-054 | I open a patient's case summary | the page loads | the top card shows the risk tier and the top evidence items, each linked to its source |
| AC-055 | the case summary | I read it | it shows evidence for and against, conflicting labels named, and the ASAS/SPARTAN criteria met and missing |

### US-023: Suggested workup with reasoning

**Priority:** high

> As a clinician, I want a suggested workup with the reasoning behind each item, so that I can decide what to test or refer.

| ID | Given | When | Then |
|---|---|---|---|
| AC-056 | a case summary | I view the suggested workup | it lists suggested items (e.g. CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral) each with a short reason |
| AC-057 | the suggested workup | I view it | it presents suggestions only and performs no ordering, scheduling, treatment or billing action |

### US-024: Decision capture

**Priority:** high

> As a clinician, I want to record a decision of agree, disagree or need more info with a reason, so that my feedback is stored to tune the engine.

| ID | Given | When | Then |
|---|---|---|---|
| AC-058 | a case summary | I record a decision of agree, disagree or need more info and enter a reason | the decision and reason are stored against the case |
| AC-059 | a case where I previously recorded a decision | I reopen it | my earlier decision and reason are shown |

## EPIC-009: Imaging-Report and Clinical-Note Signal Extraction

Imaging-report and clinical-note signals (e.g. sacroiliitis wording, inflammatory back pain in notes) are extracted via an LLM over report text. Assumption: this requires an API credential (e.g. a key set via configuration such as <your-api-key>); no imaging pixels are processed, only report text. Extracted signals feed the timeline and scoring with their source preserved.

### US-025: Extract signals from report and note text

**Priority:** high

> As a engineer, I want the app to extract axSpA-relevant signals from imaging-report and clinical-note text via an LLM, so that signals buried in free text contribute to scoring with their source.

| ID | Given | When | Then |
|---|---|---|---|
| AC-060 | a DiagnosticReport or DocumentReference with free text | extraction runs with a configured API credential | relevant signals (e.g. sacroiliitis wording, inflammatory back pain) are extracted and linked back to the source text |
| AC-061 | a report | extraction runs | only report text is processed and no imaging pixels are read |
| AC-062 | no API credential is configured | extraction is attempted | the system reports the missing credential clearly and does not fail silently |

## EPIC-010: Demo Odyssey Replay

A demo 'odyssey replay' that shows 'what happened' versus 'with the copilot' for a persona, including the lead time gained and the facts nobody connected. Supports the <60-second ingest-to-summary demo run and cohort metrics backing the story.

### US-026: Side-by-side odyssey replay

**Priority:** high

> As a demo viewer, I want a side-by-side replay of 'what happened' versus 'with the copilot', so that I can see the diagnostic odyssey shortened convincingly.

| ID | Given | When | Then |
|---|---|---|---|
| AC-063 | a scripted persona (e.g. Marcus, hero-01) | I open the odyssey replay | I see 'what happened' and 'with the copilot' side by side with the lead time gained |
| AC-064 | the replay | I view it | it highlights the facts across providers that nobody connected |

### US-027: Ingest-to-summary demo run

**Priority:** medium

> As a demo operator, I want a single persona to go from ingest to clinician summary in under 60 seconds, so that the live demo lands.

| ID | Given | When | Then |
|---|---|---|---|
| AC-065 | a supplied persona file | I run the ingest-to-summary demo path for that one persona | the clinician case summary is produced in under 60 seconds |

### US-028: Cohort metrics view

**Priority:** low

> As a demo viewer, I want to see cohort metrics backing the story, so that the numbers support the narrative.

| ID | Given | When | Then |
|---|---|---|---|
| AC-066 | the labeled metrics cohort has been scored | I open the metrics view | I see lead-time and flag-traceability metrics computed over the cohort |

## EPIC-011: Project Structure and Documentation

A basic runnable project structure with REST APIs behind the two app sides, database integration for the canonical FHIR model and captured decisions, and basic documentation covering setup, supplying synthetic data and the model artifact, and configuring the LLM credential. Assumption: payments are not applicable to this PoC. Assumption: no production security certification in the PoC though the design should not block it later.

### US-029: REST APIs and database integration

**Priority:** high

> As a engineer, I want REST APIs backed by a database for ingestion, timeline, scoring, worklist, case summary and decisions, so that the two app sides share one consistent backend.

| ID | Given | When | Then |
|---|---|---|---|
| AC-067 | the backend is running | a client calls the documented REST endpoints for timeline, scoring, worklist, case summary or decision capture | it receives the expected data and persisted changes are stored in the database |
| AC-068 | a request to a protected clinician endpoint | the caller is not authenticated | the request is rejected |

### US-030: Basic setup and operations documentation

**Priority:** medium

> As a new engineer or demo operator, I want documentation for setting up and running the PoC, so that I can stand up the demo and load the supplied data.

| ID | Given | When | Then |
|---|---|---|---|
| AC-069 | the repository | I follow the setup documentation | I can run both app sides locally |
| AC-070 | the documentation | I read it | it explains how to supply the synthetic data and model artifact and how to configure the LLM credential using a placeholder such as <your-api-key>, with no real credential shown |
<!-- sdlc:auto:end epics -->
