# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `288d520` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI is a generated proof-of-concept for an axSpA 'Diagnostic Odyssey Copilot'. The repository holds two separate generated applications: a React 19 + Vite single-page app (frontend/) whose screens were design-approved and run against seeded sample data, and a FastAPI 0.115 service (backend/) built around SQLAlchemy models, Alembic migrations, and a rules-plus-model axSpA scoring/ingestion pipeline. The backend persists to SQLite locally by default (PostgreSQL 16 in deployment/tests) and uses Redis-backed queues for background work; the frontend talks to it through a generated openapi-fetch client. Deployment is to AWS (ECR image + Amplify branch) via GitHub Actions using OIDC, with no secrets stored in the repo.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for the Vite/React 19 frontend, npm scripts)
- Python 3.12 (matches backend/Dockerfile)
- Docker and Docker Compose (for the db/redis/redis-queue services)
- PostgreSQL 16 (used by docker-compose and required for the full backend test suite, see TESTING.md)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. cd frontend && npm install
3. cd backend && cp ../.env.example .env, then fill in every <...> placeholder (BOOTSTRAP_ADMIN_EMAIL/PASSWORD, SMOKE_TEST_EMAIL/PASSWORD, ANTHROPIC_API_KEY, SESSION_INACTIVITY_MINUTES, etc.) and export them or load the .env with your tooling.
4. From the repository root, in another shell: docker compose up -d db redis redis-queue
5. cd backend && pip install -r requirements.txt
6. Place the supplied synthetic persona files under backend/app/data/personas/<persona-id>/ as <persona-id>-fhir.json and <persona-id>-claims.json, and the supplied risk model artifact at backend/app/data/models/risk-model-v1.pkl (none of this is committed).
7. Start the backend: uvicorn app.main:app --reload (it applies Alembic migrations and seeds the admin/demo users on startup).
8. In the frontend directory, start the SPA: npm run dev.
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| frontend dev | `npm run dev` | Runs the Vite dev server for the React SPA (frontend/). |
| frontend build | `npm run build` | Bundles the frontend app (does not typecheck). |
| frontend preview | `npm run preview` | Serves the built frontend bundle. |
| infra services | `docker compose up -d db redis redis-queue` | Starts PostgreSQL and the two Redis instances the backend expects locally, from the repo root. |
| backend dev | `uvicorn app.main:app --reload` | Runs the FastAPI backend; applies Alembic migrations and seeds starter users on startup (run from backend/). |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend/` | FastAPI service: app/, alembic/, tests/, scripts/, Dockerfile, requirements.txt. |
| `backend/app/` | Application code: routers, models, schemas, services, auth, scoring, conditions packs, database setup, main entrypoint. |
| `backend/alembic/` | Alembic migration environment and versioned migration scripts that define the schema. |
| `backend/tests/` | Pytest suite, split into unit/ and integration/ (one test file per user story, e.g. test_us014_scoring.py). |
| `backend/scripts/` | Utility scripts: export_openapi.py (generates openapi.json for the frontend) and smoke.py. |
| `frontend/` | Vite + React 19 SPA: src/, e2e/, config files, package.json. |
| `frontend/src/` | Application source: screens/, blocks/, lib/, api/ client and generated schema, App.tsx shell/router, main.tsx entrypoint. |
| `frontend/e2e/` | Playwright end-to-end specs and support fixtures. |
| `.github/workflows/` | CI/CD: deploy.yml builds and pushes the backend image to ECR and deploys the frontend build to AWS Amplify via OIDC. |
| `.devcontainer/` | Devcontainer configuration for a consistent local development environment. |
| `docker-compose.yml` | Local Postgres and two Redis services (cache and queue) the backend depends on. |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend Pydantic models extend ApiModel (app/api_model.py) so all JSON request/response fields are camelCase.
- Routers are organized one per architecture component (ingest, invite, patients, share, worklist) and built with protected_router() so the auth dependency (current_user) is enforced at the router level, not per-handler.
- Business logic lives in app/services.py; routers only translate HTTP in and out of service functions.
- SQLAlchemy models (app/models.py) use one class per entity in the approved data model; schema changes are made via Alembic migrations in alembic/versions/, never via create_all.
- Unimplemented/generated routes return a typed StubResponse rather than failing, so the OpenAPI document stays complete during generation.
- Frontend screens are one module per approved design screen under src/screens/, with shared component vocabulary in src/blocks/ and src/lib/ui.tsx, and brand tokens in src/lib/brand.ts / src/index.css.
- The frontend API client (src/api/client.ts, src/api/schema.ts) is generated from the backend's OpenAPI document via the gen:api script and should not be hand-edited.
- Session handling: the bearer token from /auth/login is stored and attached client-side (src/lib/api.ts); any 401 other than from /auth/login is treated as session expiry and routes the user back to sign-in.
- Backend test files are named by user story/test case (test_usNNN_feature.py, tcNNN in test names) to trace back to acceptance criteria, per TESTING.md.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| frontend unit | `npm test` | Runs Vitest component tests located beside the components in src/. |
| frontend lint | `npm run lint` | Runs ESLint over the frontend app; gated in CI/development. |
| frontend typecheck | `npm run typecheck` | Runs tsc --noEmit (not run by build). |
| frontend e2e install | `npm run test:e2e:install` | Installs the Playwright Chromium browser. |
| frontend e2e | `npm run test:e2e` | Runs Playwright acceptance specs from e2e/, booting the backend (SQLite) and a preview build locally unless E2E_BASE_URL is set. |
| backend tests | `pytest` | Runs the backend pytest suite (unit + integration); see TESTING.md for running against PostgreSQL. |
| backend lint | `ruff check .` | Lints the backend with Ruff. |
| backend format check | `ruff format .` | Formats/checks backend code style with Ruff. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails at startup with an error about alembic.ini being missing. | Ensure alembic.ini and the alembic/ directory sit beside app/ (the Dockerfile copies both); prepare_database() refuses to start without them. |
| Frontend requests are blocked by CORS. | Run the frontend on http://localhost:5173 or http://127.0.0.1:5173 (the backend's default dev origins), or set ALLOWED_ORIGINS on the backend to the frontend's actual origin. |
| Ingesting a persona or triggering a score fails because files are missing. | Place the supplied FHIR bundle/claims files under backend/app/data/personas/<persona-id>/ and the risk model artifact at backend/app/data/models/risk-model-v1.pkl, as described in README.md; these are not committed to the repo. |
| Backend can't reach Postgres/Redis. | Start the infra services first from the repo root with docker compose up -d db redis redis-queue, before starting uvicorn. |
| Session unexpectedly ends while using the app. | This is expected once SESSION_INACTIVITY_MINUTES elapses, the user signs out, or an admin deactivates the account; any protected call then returns 401 and the SPA redirects to sign-in (src/lib/api.ts). |
<!-- sdlc:auto:end troubleshooting -->
