# AI Story Studio Project Handoff

Snapshot date: 2026-11-29

## Project Overview

AI Story Studio is a local-first workspace for planning and producing cinematic stories. The current application supports local project and chapter management. It does not currently call AI providers or generate images, audio, or video.

Project requirements from `.github/instructions/ai-story-studio.instructions.md`:

- Prefer free and open-source components.
- No mandatory paid APIs, subscriptions, credits, or cloud services.
- Prefer local processing and check model licences and hardware requirements before adding models.
- Develop one module at a time, preserve existing work, and test each feature.

The development machine described in the project instructions is Windows 11, Intel i5-1240P, Intel UHD Graphics, 8 GB RAM (upgrade to 16 GB planned), and no dedicated NVIDIA GPU. Large local generation workloads are not a Phase 2.1 assumption.

## Current Folder Structure

Generated and user-data directories are shown as locations but are not tracked by Git.
Transient `.pytest_cache/` and Python `__pycache__/` directories may also exist locally; they are generated and ignored.

```text
AI_STORY_STUDIO/
├── .github/
│   └── instructions/
│       └── ai-story-studio.instructions.md
├── backend/
│   ├── app/
│   │   ├── api/                 # health, projects, chapters
│   │   │   ├── chapters.py
│   │   │   ├── health.py
│   │   │   └── projects.py
│   │   ├── core/                # settings and SQLAlchemy session/engine
│   │   │   ├── config.py
│   │   │   └── database.py
│   │   ├── models/              # Project and Chapter
│   │   │   ├── chapter.py
│   │   │   └── project.py
│   │   ├── schemas/             # Pydantic request/response models
│   │   │   ├── chapter.py
│   │   │   └── project.py
│   │   ├── services/            # project and chapter operations
│   │   │   ├── chapter_service.py
│   │   │   └── project_service.py
│   │   ├── __init__.py
│   │   └── main.py              # FastAPI app and router registration
│   ├── tests/
│   │   ├── conftest.py          # temporary SQLite database for pytest
│   │   └── test_api.py
│   ├── .venv/                   # local, ignored Python environment
│   ├── pytest.ini
│   └── requirements.txt
├── docs/
│   ├── DEVELOPMENT_HISTORY.md
│   ├── NEXT_STEPS.md
│   ├── PHASE_1.md
│   └── PROJECT_HANDOFF.md
├── frontend/
│   ├── .gitignore
│   ├── .oxlintrc.json
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── README.md
│   ├── public/
│   │   ├── favicon.svg
│   │   └── icons.svg
│   ├── src/
│   │   ├── components/          # shared UI (BackendStatus)
│   │   │   └── BackendStatus.tsx
│   │   ├── features/
│   │   │   ├── chapters/        # chapter workspace and dialog
│   │   │   │   ├── ChapterDialog.tsx
│   │   │   │   └── ChapterWorkspace.tsx
│   │   │   ├── projects/        # sidebar, dialog, legacy ProjectsPanel
│   │   │   │   ├── ProjectDialog.tsx
│   │   │   │   ├── ProjectSidebar.tsx
│   │   │   │   └── ProjectsPanel.tsx
│   │   │   └── StoryDashboard.tsx
│   │   ├── services/             # typed API client
│   │   │   └── api.ts
│   │   ├── pages/                 # reserved; currently empty
│   │   ├── styles/                # reserved; currently empty
│   │   ├── assets/
│   │   │   ├── hero.png
│   │   │   ├── react.svg
│   │   │   └── vite.svg
│   │   ├── App.css
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── tests/                    # Node built-in API client tests
│   │   └── api.test.mjs
│   ├── node_modules/             # local, ignored npm dependencies
│   ├── dist/                     # generated, ignored production build
│   ├── tsconfig.app.json
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   └── vite.config.ts
├── modules/                      # reserved for future domain modules; currently empty
├── output/                       # generated media; ignored by Git
│   └── .gitkeep
├── scripts/
│   ├── start-backend.ps1
│   └── start-frontend.ps1
├── tests/                        # reserved root test directory; currently empty
├── workspace/                    # user data; ignored by Git
│   ├── .gitkeep
│   └── ai_story_studio.db
├── .gitignore
└── README.md
```

`frontend/src/features/projects/ProjectsPanel.tsx` is the earlier standalone project-list component from frontend/backend integration. The active Phase 2.1 experience is `StoryDashboard.tsx` with `ProjectSidebar.tsx`, `ProjectDialog.tsx`, `ChapterWorkspace.tsx`, and `ChapterDialog.tsx`.

## Technology and Installed Versions

The active backend virtual environment uses Python 3.12.10. Python 3.14.0 remains installed separately and was not replaced. Node.js and npm versions are from the development machine at handoff.

| Component | Installed version | Role |
|---|---:|---|
| Python | 3.12.10 | Backend virtual environment |
| Python (separate install) | 3.14.0 | Preserved system installation |
| Node.js | 24.19.0 | Frontend runtime and test runner |
| npm | 11.17.0 | Frontend package manager |
| FastAPI | 0.115.12 | HTTP API |
| Uvicorn | 0.34.2 | Local ASGI server |
| SQLAlchemy | 2.0.41 | SQLite ORM |
| Pydantic | 2.14.4 | API data validation and serialization |
| pydantic-settings | 2.9.1 | Environment-based configuration |
| pytest | 8.3.5 | Backend tests |
| HTTPX | 0.28.1 | FastAPI TestClient transport |
| React | 19.3.1 | Frontend UI |
| React DOM | 19.3.1 | Browser mounting |
| TypeScript | 7.0.2 | Frontend type checking |
| Vite | 8.4.0 | Development server and production bundler |
| @vitejs/plugin-react | 6.3.0 | Vite React integration |
| Oxlint | 1.95.0 | Frontend lint |
| @types/node | 26.6.11 | Node type definitions |
| @types/react | 19.3.3 | React type definitions |
| @types/react-dom | 19.3.0 | React DOM type definitions |

SQLite is accessed through Python's built-in `sqlite3` driver via SQLAlchemy. There is no separate database server.

## Backend Architecture

- `backend/app/main.py` creates the FastAPI application, registers CORS for the local Vite origin, imports the models, registers routers, and creates mapped tables with SQLAlchemy metadata at startup and for test-client imports.
- `backend/app/core/config.py` resolves the project root and workspace path. Settings use the `AI_STORY_STUDIO_` environment prefix.
- `backend/app/core/database.py` creates the SQLAlchemy engine and session factory. Request-scoped sessions are yielded by `get_db()` and closed after each request.
- `backend/app/models/` defines persisted SQLAlchemy entities.
- `backend/app/schemas/` defines validated Pydantic request/response shapes.
- `backend/app/services/` owns project/chapter lookup and persistence logic.
- `backend/app/api/` maps HTTP routes to services.

Pytest sets `AI_STORY_STUDIO_DATABASE_URL` in `backend/tests/conftest.py` before application imports. Tests use a temporary SQLite file, dispose the test engine, and remove only that temporary directory at the end of pytest. They do not use the application database.

## Frontend Architecture

- `frontend/src/main.tsx` mounts React in Strict Mode.
- `frontend/src/App.tsx` checks backend health and hands connection state to the dashboard.
- `frontend/src/features/StoryDashboard.tsx` coordinates project and chapter data and UI actions.
- Project and chapter dialogs are reusable form components; the sidebar and chapter workspace are separate presentation components.
- `frontend/src/services/api.ts` contains typed interfaces and a shared `fetch` helper for the FastAPI contract, including readable backend/validation errors.
- Vite proxies `/api` requests to `http://127.0.0.1:8000` during development.
- No frontend dependency for a state store, router, UI kit, or API client is currently installed.

## Database and Current Records

The application database path is:

```text
workspace/ai_story_studio.db
```

The `workspace/` directory is excluded from Git. The database is local user data; do not replace it or run tests against it.

### Schema

`projects`:

| Column | Type/meaning |
|---|---|
| `id` | Integer primary key, indexed |
| `name` | Required string, maximum 200 characters at API validation |
| `description` | Text, default empty; maximum 5,000 characters at API validation |
| `created_at` | `DateTime`; default is generated with `datetime.now(timezone.utc)` |
| `updated_at` | `DateTime`; UTC default and update timestamp |

`chapters`:

| Column | Type/meaning |
|---|---|
| `id` | Integer primary key, indexed |
| `project_id` | Required indexed foreign key to `projects.id`, declared with `ON DELETE CASCADE` |
| `title` | Required string, maximum 200 characters; blank-only titles are rejected |
| `content` | Text, default empty; maximum 100,000 characters at API validation |
| `position` | Integer order within its project; new chapters are appended after the current maximum |
| `created_at` | `DateTime`; default is generated with `datetime.now(timezone.utc)` |
| `updated_at` | `DateTime`; UTC default and update timestamp |

SQLite's SQLAlchemy `DateTime` columns are declared without `timezone=True`; values read back from SQLite may therefore be naïve datetimes even though the Python defaults are UTC-aware.

There is no Alembic migration history yet. SQLAlchemy `create_all()` creates missing tables; it is not a general schema migration tool. Plan a migration approach before non-additive schema changes.

### Database Record Snapshot (2026-11-29)

The live API returned seven projects:

| ID | Name |
|---:|---|
| 1-4 | `Test Story` (four records from early pre-isolation test runs) |
| 5 | `Frontend Integration Check 20261129` |
| 6 | `My First AI Story` |
| 7 | `Phase 2.1 Workspace Check - Updated` |

Project 7 has one chapter at this snapshot: ID 1, `The Lantern at Dusk - Revised`, position 1. It contains the note created during live UI verification. A separate temporary chapter used to verify deletion was removed through the UI. These are a dated snapshot; query the database for current records before relying on them.

## API Routes

All routes are served by FastAPI at `http://127.0.0.1:8000`.

| Method | Route | Behavior |
|---|---|---|
| `GET` | `/api/health` | Returns service health (`status`, `service`) |
| `GET` | `/api/projects` | Lists projects ordered by most recently updated |
| `POST` | `/api/projects` | Creates project from `name`, optional `description`; returns 201 |
| `GET` | `/api/projects/{project_id}` | Opens a project; 404 if missing |
| `PUT` | `/api/projects/{project_id}` | Updates project `name` and `description`; 404 if missing |
| `GET` | `/api/projects/{project_id}/chapters` | Lists chapters ordered by position; 404 if project missing |
| `POST` | `/api/projects/{project_id}/chapters` | Adds a chapter from `title`, optional `content`; returns 201 |
| `PUT` | `/api/projects/{project_id}/chapters/{chapter_id}` | Updates chapter title/content, scoped to the project |
| `DELETE` | `/api/projects/{project_id}/chapters/{chapter_id}` | Deletes a project-scoped chapter; returns 204 |

Pydantic returns 422 for invalid request data. Missing project/chapter resources return 404. Chapter deletion is available through the route above; project deletion is not currently exposed.

## Launch and Development Commands

Run commands from the repository root in PowerShell.

Backend:

```powershell
.\scripts\start-backend.ps1
```

The script starts Uvicorn with reload at `http://127.0.0.1:8000`.

Frontend (in another terminal):

```powershell
.\scripts\start-frontend.ps1
```

Open `http://localhost:5173`. Vite forwards `/api` to the backend.

Backend tests:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend tests, build, and lint:

```powershell
Set-Location frontend
npm test
npm run build
npm run lint
```

At the last Phase 2.1 verification, backend tests reported 5 passed (with one third-party Starlette deprecation warning), frontend API tests reported 4 passed, the build passed, lint passed, and editor diagnostics reported no errors.

## Git and Data Safety

- Branch: `main`.
- Phase 1 checkpoint: `63eef83fe42f4d226d60c8387306608cad953440` (`Complete Phase 1 application foundation and frontend integration`).
- Phase 2.1 changes and the handoff documentation are working-tree changes and are not part of that Phase 1 commit.
- No commit or push was requested for Phase 2.1 or these docs.
- Root `.gitignore` excludes `backend/.venv/`, Python caches, pytest cache, `workspace/`, `output/`, environment files, and VS Code settings. The frontend ignore file excludes `node_modules/` and build output.
- Before future commits, review `git status --short --branch` and `git diff`/`git diff --cached`.
