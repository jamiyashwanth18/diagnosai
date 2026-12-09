# API Reference

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start endpoints -->
| Method | Path | Handler | Source | Summary |
|---|---|---|---|---|
| POST | /auth/login | login | `backend/app/auth.py:130` | — |
| GET | /auth/me | me | `backend/app/auth.py:138` | — |
| GET | /health | health | `backend/app/main.py:88` | Liveness probe, and the only route here that is not a stub. |
<!-- sdlc:auto:end endpoints -->

<!-- sdlc:auto:start drift -->
**Designed but missing:**

- DELETE /patients/{id}
- GET /cohort/metrics
- GET /ingest/{job_id}
- GET /invite/{token}/personas
- GET /patients
- GET /patients/{id}/case-summary
- GET /patients/{id}/decision
- GET /patients/{id}/odyssey-replay
- GET /patients/{id}/resources/{resource_id}
- GET /patients/{id}/timeline
- GET /patients/{id}/visit-prep
- GET /shared/{token}
- GET /worklist
- POST /auth/logout
- POST /ingest
- POST /patients/{id}/decision
- POST /patients/{id}/intake
- POST /patients/{id}/score
- POST /patients/{id}/share
- POST /patients/{id}/workup-outcome

**Code only:**

- GET /auth/me
<!-- sdlc:auto:end drift -->

<!-- sdlc:auto:start source -->
Generated from commit `9d525bc`
<!-- sdlc:auto:end source -->
