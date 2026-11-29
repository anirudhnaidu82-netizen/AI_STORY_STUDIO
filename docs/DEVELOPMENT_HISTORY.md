# AI Story Studio Development History

Snapshot date: 2026-11-29

## Phase 1: Application Foundation

Phase 1 established a local-first React + TypeScript + Vite frontend and FastAPI + SQLite backend. Python 3.12.10 was installed alongside the existing Python 3.14.0, and the backend virtual environment was created at `backend/.venv/`.

The backend foundation added settings, SQLAlchemy engine/session management, the `Project` model, Pydantic project schemas, health and project-list/create routes, and isolated pytest configuration. The frontend began as a Vite React shell. Root ignore rules keep the virtual environment, build output, caches, workspace database, and generated output out of source control.

### Phase 1 Checkpoint

- Commit: `63eef83fe42f4d226d60c8387306608cad953440`
- Subject: `Complete Phase 1 application foundation and frontend integration`
- Branch at this history snapshot: `main`
- Python 3.14 was preserved; Python 3.12 was installed separately and used by the project venv.

## Frontend/Backend Integration

A reusable typed TypeScript API client was added. The Vite development server proxies `/api` to FastAPI. The first working frontend flow checked `/api/health`, listed projects, and created projects using only the existing Pydantic `name` and `description` request fields.

The live integration check created project ID 5, `Frontend Integration Check 20261129`, and verified that it appeared through the proxy and persisted in SQLite.

## Phase 2.1: Story Project and Chapter Management

Phase 2.1 added project retrieval and update operations, an additive `chapters` table, chapter CRUD routes/services/schemas, and project-scoped chapter validation. The React interface was reorganized as a dark cinematic Story Studio dashboard with a project library, project dialogs, a chapter workspace, and chapter dialogs.

The live UI check created project ID 7, renamed it to `Phase 2.1 Workspace Check - Updated`, created and edited chapter ID 1, then created and deleted a temporary second chapter to verify deletion. Reopening the project after reload returned the persisted project and remaining chapter. Original project IDs 1-6 were confirmed still present.

No screenplay generation, AI provider, model, image generation, or video generation was introduced.

## Bugs and Corrections

- **Test client schema was missing:** The initial API test client did not reliably execute the application startup hook, so project insertion failed with `no such table`. Schema creation is now registered in the FastAPI lifespan and also performed at import for test-client use.
- **Tests wrote to application SQLite:** Early Phase 1 tests used the real workspace database and created four `Test Story` rows. `backend/tests/conftest.py` now redirects the settings environment variable to a temporary SQLite file before importing the app, disposes the test engine, and cleans up its temporary directory.
- **VS Code selected the wrong Python environment:** Pylance initially reported installed FastAPI/SQLAlchemy packages as unresolved. Selecting `backend/.venv/Scripts/python.exe` resolved those environment diagnostics; the Python 3.14 installation remained intact.
- **React effect lint warning:** Project-list loading originally reset state synchronously inside an effect. Loading is now derived from the completed refresh key, eliminating the warning.
- **Frontend API test mock mismatch:** The first project read test mock returned a list for the detail route. The mock was corrected to return a single project for `/api/projects/{id}`.
- **CSS compatibility diagnostic:** The chapter preview initially used only `-webkit-line-clamp`; the standard `line-clamp` declaration was added alongside the WebKit behavior.
- **Long project names overflowed the sidebar:** Sidebar flex children were constrained so project labels truncate rather than expanding the viewport.

## Verification History

### Phase 1

- Backend API tests passed.
- React + TypeScript production build passed.
- Frontend lint passed.
- Live health endpoint and Vite-to-FastAPI proxy were checked.
- Project creation through the frontend was confirmed in SQLite.

### Phase 2.1 (latest recorded verification)

- Backend: `5 passed`; one existing Starlette `BlockingPortal` deprecation warning.
- Frontend API service tests: `4 passed` using Node's built-in test runner.
- `npm run build`: passed.
- `npm run lint`: passed.
- VS Code Problems for relevant code: no errors.
- Live create/edit/open and chapter create/edit/delete workflows completed.
- Direct read-only SQLite inspection confirmed the project and chapter persisted and project IDs 1-6 remained.
- Desktop and 390px mobile viewport checks found no horizontal overflow.

## Current Git State

The Phase 1 commit remains `63eef83fe42f4d226d60c8387306608cad953440` on `main`. Phase 2.1 implementation changes are present in the working tree but were not committed or pushed. The three handoff documents and README links are also documentation-only working-tree changes; no commit is being made as part of this handoff task.

At this snapshot, the Phase 2.1 working-tree changes cover:

- Backend: project update/detail routes and schemas; chapter model, schema, service, and routes; application router registration; and CRUD/validation tests.
- Frontend: dashboard composition and styling; project and chapter dialogs/workspaces/sidebar; typed project/chapter API methods; and four API client tests plus the `npm test` script.
- Documentation: `README.md` links and the three handoff/history/roadmap files.

Use `git status --short --branch` for the exact path-level status; do not assume any of these changes have been committed.

Check the current state before continuing:

```powershell
git status --short --branch
git log -1 --oneline
```
