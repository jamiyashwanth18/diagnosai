# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `b237469` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI is a Quorq AI SDLC platform-generated repository for a 'Diagnostic Odyssey Copilot' (axSpA) proof of concept, split into two independently runnable apps in one repo: a Vite + React 19 single-page frontend whose screens were approved against seeded sample data, and a FastAPI 0.115 backend with SQLAlchemy models, Alembic migrations, and a rules-plus-model scoring/ingestion pipeline for patient FHIR data. The backend defaults to a local SQLite file for zero-setup development, applies Alembic migrations and seeds starter users on startup, and uses PostgreSQL plus Redis/RQ queues when run via docker-compose for a fuller local or deployed environment. The frontend calls the backend through a generated openapi-fetch client and is not yet wired to every backend route.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for the frontend, React 19 / Vite 6 / TypeScript 5.6)
- Python 3.12 (matches backend/Dockerfile)
- pip
- Docker and Docker Compose (for PostgreSQL and Redis via docker-compose.yml)
- npx/Playwright browser deps (only for frontend/e2e tests)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy the environment template: `cp .env.example .env` (run from the repo root as shown in README.md), then fill in each `<...>` placeholder value and export it or load it with a tool that reads `.env`.
3. From the repository root, start the supporting services: `docker compose up -d db redis redis-queue`.
4. In the backend/ directory, install Python dependencies: `pip install -r requirements.txt`.
5. Place the supplied synthetic FHIR bundle/claims files under `backend/app/data/personas/<persona-id>/` as `<persona-id>-fhir.json` and `<persona-id>-claims.json`.
6. Place the supplied risk model artifact at `backend/app/data/models/risk-model-v1.pkl`.
7. Start the backend: `uvicorn app.main:app --reload` (from backend/). It runs Alembic migrations and seeds the bootstrap admin and demo clinician accounts on startup.
8. In the frontend/ directory, install Node dependencies: `npm install`.
9. Start the frontend: `npm run dev`.
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| backend dev server | `uvicorn app.main:app --reload` | Runs the FastAPI backend locally (from backend/), applying migrations and seeding users on startup. |
| frontend dev server | `npm run dev` | Runs the Vite dev server for the React SPA (from frontend/). |
| frontend build | `npm run build` | Bundles the frontend with Vite; does not typecheck. |
| frontend preview | `npm run preview` | Serves the built frontend bundle locally. |
| start supporting services | `docker compose up -d db redis redis-queue` | Starts PostgreSQL and the two Redis instances defined in docker-compose.yml. |
| generate API client | `npm run gen:api` | Exports the backend's OpenAPI schema and regenerates the frontend's typed API client (src/api/schema.ts). |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend/` | FastAPI service: app code, Alembic migrations, tests, Dockerfile. |
| `backend/app` | Application package: main.py entrypoint, models, schemas, routers, services, auth, scoring, conditions packs, seed data config. |
| `backend/alembic` | Alembic migration environment and versioned migration scripts applied automatically at startup. |
| `backend/scripts` | Developer scripts: export_openapi.py (OpenAPI export), smoke.py (smoke test). |
| `backend/tests` | Unit and integration pytest suites, one integration test file per user story (US-xxx). |
| `frontend/` | Vite + React SPA: approved screens running on seeded sample data. |
| `frontend/src` | Application source: screens/, blocks/ (UI vocabulary), api/ (generated client and schema), lib/ (api/navigation/brand/icon helpers). |
| `frontend/e2e` | Playwright end-to-end acceptance specs and support fixtures. |
| `.github/workflows` | CI/CD: deploy.yml builds the backend image, builds and deploys the frontend to AWS Amplify via OIDC. |
| `.devcontainer` | Devcontainer configuration for a consistent development environment. |
| `.quorq` | Quorq AI SDLC platform metadata (handoff and project-start records). |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend Pydantic models all extend ApiModel (app/api_model.py), which exposes JSON fields in camelCase while the Python code uses snake_case.
- Every clinician-protected FastAPI router is built with `protected_router()` (app/routers/__init__.py), which attaches the `current_user` auth dependency at the router level so no handler can skip it.
- One SQLAlchemy model class per entity in the approved data model (app/models.py); latest-state tables (e.g. Score, Decision) are replaced in place rather than appended to.
- Database schema changes only via Alembic migrations in backend/alembic/versions/, never via `create_all`; the app runs `alembic upgrade head` on startup.
- Generated-but-unimplemented backend routes return a typed `StubResponse` placeholder rather than raising, keeping the service startable and its OpenAPI spec complete.
- Frontend screens live one module per approved screen under src/screens/, built from the shared component/icon vocabulary in src/lib/ui.tsx and src/lib/icons.tsx, and styled from brand tokens in src/lib/brand.ts / src/index.css.
- Frontend API calls go only through the generated client in src/api/client.ts (regenerated via `npm run gen:api`), never raw fetch.
- Test files are colocated: Vitest component tests beside the component (e.g. src/screens/Foo.test.tsx), Playwright specs under frontend/e2e; backend integration tests are one file per user story, named with its test case id (e.g. tc102) per TESTING.md.
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `pytest` | Runs backend unit and integration tests (requires PostgreSQL for full suite per TESTING.md); writes JUnit XML to reports/junit/pytest.xml. |
| backend lint | `ruff check .` | Lints the backend Python code. |
| backend format | `ruff format .` | Formats the backend Python code. |
| frontend unit tests | `npm run test` | Runs Vitest component tests under src/, with coverage and JUnit reporting. |
| frontend e2e tests | `npm run test:e2e` | Runs Playwright acceptance tests from frontend/e2e; builds/serves the app locally unless E2E_BASE_URL is set. |
| frontend e2e browser install | `npm run test:e2e:install` | Installs the Chromium browser Playwright needs before running e2e tests. |
| frontend lint | `npm run lint` | Runs ESLint over the frontend app; this is the gate the platform runs during development. |
| frontend typecheck | `npm run typecheck` | Runs `tsc --noEmit`; not run by `npm run build`, worth fixing before relying on it. |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails to start with an error about alembic.ini or migrations missing. | Ensure alembic.ini and the alembic/ directory sit beside backend/app/ (the Dockerfile copies both); do not remove them when copying only app/. |
| Ingest or scoring calls fail because persona or model files are missing. | Place the supplied FHIR bundle/claims files under backend/app/data/personas/<persona-id>/ and the risk model artifact at backend/app/data/models/risk-model-v1.pkl before calling ingest or score endpoints; these are not committed to the repo. |
| Frontend calls to the backend are blocked by CORS. | Set ALLOWED_ORIGINS in the backend environment to the frontend's origin (comma-separated); without it only http://localhost:5173 and http://127.0.0.1:5173 are allowed. |
| User is unexpectedly redirected to sign-in while using the app. | This is expected session-expiry behavior: any protected call returning 401 (session inactivity timeout, revoked session, or deactivated account) clears the stored session token and routes back to /sign-in; sign in again to continue. |
| Backend tests fail or behave differently than expected locally. | See TESTING.md: the full pytest suite expects PostgreSQL, not the default SQLite file; point DATABASE_URL at a Postgres instance (e.g. the one started via docker compose) before running `pytest`. |
| `npm run build` succeeds but the app has type errors. | Run `npm run typecheck` (`tsc --noEmit`) separately; the build step does not typecheck, so generated screens can render while failing strict TypeScript checks. |
<!-- sdlc:auto:end troubleshooting -->
