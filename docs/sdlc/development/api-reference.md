# API Reference

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start endpoints -->
| Method | Path | Handler | Source | Summary |
|---|---|---|---|---|
| GET | — | list_patients_endpoint | `backend/app/routers/patients.py:107` | — |
| GET | — | worklist | `backend/app/routers/worklist.py:19` | — |
| POST | — | ingest | `backend/app/routers/ingest.py:32` | — |
| GET | / | list_widgets | `backend/tests/unit/test_routers.py:21` | — |
| POST | /auth/login | login | `backend/app/auth.py:190` | — |
| POST | /auth/logout | logout | `backend/app/auth.py:203` | — |
| GET | /auth/me | me | `backend/app/auth.py:198` | — |
| GET | /health | health | `backend/app/main.py:95` | Liveness probe, and the only route here that is not a stub. |
| GET | /invite/{token}/personas | list_invite_personas | `backend/app/routers/invite.py:20` | — |
| POST | /patients/{patient_id}/share | create_share | `backend/app/routers/share.py:35` | — |
| GET | /{job_id} | ingest_status | `backend/app/routers/ingest.py:51` | — |
| DELETE | /{patient_id} | delete_patient_endpoint | `backend/app/routers/patients.py:248` | — |
| GET | /{patient_id}/case-summary | case_summary | `backend/app/routers/patients.py:137` | — |
| GET | /{patient_id}/decision | read_decision | `backend/app/routers/patients.py:271` | — |
| POST | /{patient_id}/decision | submit_decision | `backend/app/routers/patients.py:263` | — |
| POST | /{patient_id}/intake | submit_intake_answer | `backend/app/routers/patients.py:161` | — |
| GET | /{patient_id}/resources/{resource_id} | get_resource | `backend/app/routers/patients.py:230` | — |
| POST | /{patient_id}/score | score_patient | `backend/app/routers/patients.py:118` | — |
| GET | /{patient_id}/timeline | timeline | `backend/app/routers/patients.py:180` | — |
| GET | /{patient_id}/visit-prep | visit_prep | `backend/app/routers/patients.py:200` | — |
| POST | /{patient_id}/workup-outcome | submit_workup_outcome | `backend/app/routers/patients.py:214` | — |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- DELETE /patients/{id}
- GET /cohort/metrics
- GET /ingest/{job_id}
- GET /patients
- GET /patients/{id}/case-summary
- GET /patients/{id}/decision
- GET /patients/{id}/odyssey-replay
- GET /patients/{id}/resources/{resource_id}
- GET /patients/{id}/timeline
- GET /patients/{id}/visit-prep
- GET /shared/{token}
- GET /worklist
- POST /ingest
- POST /patients/{id}/decision
- POST /patients/{id}/intake
- POST /patients/{id}/score
- POST /patients/{id}/share
- POST /patients/{id}/workup-outcome

**Code only:**

- DELETE /{patient_id}
- GET /
- GET /auth/me
- GET /{job_id}
- GET /{patient_id}/case-summary
- GET /{patient_id}/decision
- GET /{patient_id}/resources/{resource_id}
- GET /{patient_id}/timeline
- GET /{patient_id}/visit-prep
- POST /patients/{patient_id}/share
- POST /{patient_id}/decision
- POST /{patient_id}/intake
- POST /{patient_id}/score
- POST /{patient_id}/workup-outcome
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `288d520`
<!-- sdlc:auto:end source -->
