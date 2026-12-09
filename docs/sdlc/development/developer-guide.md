# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `9d525bc` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
DiagnosAI is a generated proof-of-concept codebase (PRD: 'Diagnostic Odyssey Copilot') split into two independently-running apps in one repo. The frontend is a Vite + React 19 single-page app whose screens were already approved by the team and currently run entirely on seeded sample data rather than live API calls. The backend is a FastAPI 0.115 service that, at this stage, only has a health check and a working sign-in (app/auth.py); every other route is a generated stub returning a typed 'not implemented' placeholder, with SQLAlchemy models, Alembic migrations and a Pydantic schema layer in place for future endpoints. The approved stack is React, FastAPI, PostgreSQL 16, deployed on AWS.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js (for npm/Vite/React 19 frontend tooling)
- Python 3.12 (matches backend/Dockerfile)
- pip
- Docker and Docker Compose (for PostgreSQL/Redis via docker-compose.yml, or production-style container builds)
- PostgreSQL 16 (only required for backend tests/production; local dev defaults to SQLite)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository
2. Copy the example environment file: cp .env.example .env, and fill in any values it defines
3. (Optional) Start supporting services: docker compose up -d db redis redis-queue
4. Frontend: cd frontend && npm install
5. Backend: cd backend && pip install -r requirements.txt
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| frontend dev | `cd frontend && npm run dev` | Starts the Vite dev server for the React SPA |
| backend dev | `cd backend && uvicorn app.main:app --reload` | Runs the FastAPI app; on startup it applies Alembic migrations and seeds initial users, defaulting to a local SQLite database unless DATABASE_URL is set |
| compose infra | `docker compose up -d` | Starts PostgreSQL and the two Redis instances defined in docker-compose.yml |
| generate API client | `cd frontend && npm run gen:api` | Exports the backend's OpenAPI schema and regenerates frontend/src/api/schema.ts from it |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `backend/app` | FastAPI application code: main.py entrypoint, models.py, schemas.py, auth.py, database.py, services.py, seed.py, and routers/ for per-component endpoint routers |
| `backend/alembic` | Alembic migration environment and versioned migration scripts (versions/) that define the database schema |
| `backend/tests` | Pytest suite, split into unit/ and integration/, with shared conftest.py and helpers.py |
| `backend/scripts` | Developer scripts: export_openapi.py (for gen:api) and smoke.py |
| `frontend/src` | React application source: blocks/ (reusable UI building blocks), api/ (generated API client and schema), lib/ (api/session helpers, icons, navigation, UI primitives), main.tsx entrypoint |
| `frontend/e2e` | Playwright end-to-end specs and support fixtures |
| `.devcontainer` | VS Code/Codespaces devcontainer configuration |
| `.quorq` | Quorq platform metadata (handoff.json) for this generated project |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- All Pydantic request/response models extend ApiModel (app/api_model.py) so JSON fields are camelCase at the API boundary while Python code stays snake_case
- One backend router per approved architecture component; unimplemented routes return a typed StubResponse rather than erroring, keeping the OpenAPI spec complete before behaviour is added
- Database schema changes go through Alembic migrations in backend/alembic/versions/, never SQLAlchemy create_all
- Backend session access is via the get_db dependency, yielding one SQLAlchemy Session per request
- Frontend screens call the backend only through the generated client in frontend/src/api/client.ts, produced from the backend's OpenAPI schema via npm run gen:api
- Session auth token is stored in localStorage and sent as a bearer token, ahead of a shared project-id bearer used for all deployed calls
- Linting is enforced as a gate: ruff for backend, ESLint for frontend
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| backend tests | `cd backend && pytest` | Runs unit and integration tests (requires PostgreSQL for integration tests; see TESTING.md); writes a JUnit report to reports/junit/pytest.xml |
| backend lint | `cd backend && ruff check .` | Lints the backend code per backend/ruff.toml |
| backend format check | `cd backend && ruff format .` | Formats backend code with ruff |
| frontend unit tests | `cd frontend && npm test` | Runs Vitest component tests under src/, with coverage and a JUnit report |
| frontend e2e tests | `cd frontend && npm run test:e2e` | Runs Playwright acceptance tests from e2e/; boots backend and frontend locally unless E2E_BASE_URL is set |
| frontend lint | `cd frontend && npm run lint` | Runs ESLint over the frontend app (CI/dev gate) |
| frontend typecheck | `cd frontend && npm run typecheck` | Runs tsc --noEmit; not enforced by npm run build but worth keeping green |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Backend fails to start with a database connection error | Check DATABASE_URL; by default the app uses a local SQLite file (sqlite:///./app.db) with no setup needed, but integration tests and production deployments need PostgreSQL reachable at that URL, e.g. via docker compose up -d db |
| Frontend API calls are blocked by CORS in the browser | Set ALLOWED_ORIGINS (comma-separated) to the frontend's origin; in local dev the backend already allows http://localhost:5173 and http://127.0.0.1:5173 by default |
| npm run gen:api fails or produces no schema | Ensure the backend's virtualenv is set up at backend/.venv (or set PYTHON env var to the interpreter to use) and that the backend can be imported without a live database, since export_openapi.py runs backend/scripts/export_openapi.py |
| Playwright e2e tests time out waiting for the backend | Confirm backend/.venv exists with dependencies installed, since playwright.config.ts boots `.venv/bin/python -m uvicorn app.main:app` directly rather than using pip install at run time |
| Alembic reports an existing database with no migration history | This is handled automatically on startup (prepare_database in app/main.py stamps the base revision if tables exist without an alembic_version table), but if migrations still fail, inspect backend/alembic/versions/0001_initial.py against the actual schema |
<!-- sdlc:auto:end troubleshooting -->
