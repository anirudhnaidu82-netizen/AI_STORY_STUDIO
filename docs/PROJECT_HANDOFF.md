# AI Story Studio Project Handoff

Snapshot date: 2026-11-29

## Project status

AI Story Studio is a local-first story planning application for cinematic 2D animated Telugu stories, with an intended episode length of about five minutes. The completed application work covers project and chapter management plus the Phase 2.2 Story Outline Studio: project characters, chapter outline beats and ordered scenes.

The app does **not** currently provide screenplay editing, AI story generation, image generation, animation, voice/audio generation or video rendering/export. Current outline, character and scene information is manually authored.

Project constraints: prefer free/open-source components, local processing, and no mandatory paid services or cloud providers. The target development computer is Windows 11, Intel i5-1240P, Intel UHD Graphics, 8 GB RAM (16 GB upgrade planned), and no dedicated NVIDIA GPU.

## Current architecture

```text
React + TypeScript + Vite
        │ /api proxy
        ▼
FastAPI → Pydantic schemas → service functions → SQLAlchemy → SQLite
```

### Backend

- `backend/app/main.py` registers API routers and imports all SQLAlchemy models before calling `Base.metadata.create_all()`.
- `backend/app/core/config.py` resolves the local workspace database and supports the `AI_STORY_STUDIO_` environment prefix.
- `backend/app/core/database.py` provides the SQLite engine and request-scoped sessions; SQLite foreign-key enforcement is enabled on connections.
- `backend/app/models/` contains Project, Chapter, Character, OutlineBeat and Scene, plus the scene-character join table.
- `backend/app/schemas/` contains Pydantic request/response and ordering shapes.
- `backend/app/services/` validates resource ownership and performs persistence and ordering operations.
- `backend/app/api/` defines FastAPI endpoints.

### Frontend

- `frontend/src/App.tsx` checks backend health and mounts the dashboard.
- `frontend/src/features/StoryDashboard.tsx` coordinates project navigation, chapter editing and workspace selection.
- Project pages show episodes and the project character library. Each episode opens a workspace with Outline, Scenes and Characters tabs.
- `frontend/src/services/api.ts` provides typed calls and readable error messages for FastAPI validation/resource errors.
- Vite proxies `/api` to `http://127.0.0.1:8000` during development.
- Frontend dependencies remain React and React DOM; there is no router, state library, UI kit or component-test framework.

## Data model

The local database is `workspace/ai_story_studio.db`. Existing Project and Chapter table definitions and records are preserved.

| Entity | Ownership and purpose |
|---|---|
| Project | Story or series; owns chapters and reusable characters. |
| Chapter | Episode under a project; retains its existing title, notes/content and sequence. |
| Character | Project-level profile; may be assigned to scenes in any chapter in that project. |
| OutlineBeat | Ordered story moment belonging to a chapter. |
| Scene | Ordered scene belonging to a chapter; can reference a beat in the same chapter and characters in the same project. |
| scene_characters | Many-to-many association between scenes and project characters. |

New relationships use foreign keys. SQLite triggers additionally reject a scene-beat link across chapters and a scene-character assignment across projects. API services also validate these relationships. Deleting a character assigned to a scene returns HTTP 409; deleting a scene removes its assignments but keeps the reusable character profile.

Scene and beat duration estimates are optional nonnegative integer seconds. The scene workspace displays their total against a 5:00 planning guide; the app does not force an exact runtime.

Startup uses SQLAlchemy `create_all()` to create missing tables. It does not migrate changed columns in existing tables. There is no Alembic migration history; plan a migration approach before non-additive schema changes.

## API routes

All application routes are under `/api`.

| Method | Route | Result |
|---|---|---|
| GET | `/health` | Backend health. |
| GET/POST | `/projects` | List/create projects. |
| GET/PUT | `/projects/{project_id}` | Read/update a project. |
| GET/POST | `/projects/{project_id}/chapters` | List/create project chapters. |
| PUT/DELETE | `/projects/{project_id}/chapters/{chapter_id}` | Update/delete a project-scoped chapter. |
| GET/POST | `/projects/{project_id}/characters` | List/create reusable characters. |
| PUT/DELETE | `/projects/{project_id}/characters/{character_id}` | Update/delete a project-scoped character; deletion is blocked while assigned to scenes. |
| GET/POST | `/projects/{project_id}/chapters/{chapter_id}/outline-beats` | List/create chapter beats. |
| PUT/DELETE | `/projects/{project_id}/chapters/{chapter_id}/outline-beats/{beat_id}` | Update/delete a chapter beat. |
| PATCH | `/projects/{project_id}/chapters/{chapter_id}/outline-beats/order` | Reorder beats with `{ "ordered_ids": [...] }`. |
| GET/POST | `/projects/{project_id}/chapters/{chapter_id}/scenes` | List/create chapter scenes. |
| PUT/DELETE | `/projects/{project_id}/chapters/{chapter_id}/scenes/{scene_id}` | Update/delete a chapter scene. |
| PATCH | `/projects/{project_id}/chapters/{chapter_id}/scenes/order` | Reorder scenes with `{ "ordered_ids": [...] }`. |

Scene request/response data includes `outline_beat_id` (nullable), `character_ids`, `estimated_duration_seconds`, `position`, title and summary. Invalid request values or cross-owner links return HTTP 422; missing or out-of-scope resources return HTTP 404. Reorder requests reject duplicates and any list that does not contain every item in the chapter exactly once. A blocked character deletion returns HTTP 409.

## Tests and verification

Backend tests run with Python 3.12 from `backend/.venv`. `backend/tests/conftest.py` sets `AI_STORY_STUDIO_DATABASE_URL` to a temporary SQLite file before the app imports; the suite does not use the real workspace DB.

Latest Phase 2.2D verification:

- Backend pytest: 14 passed; one existing Starlette/AnyIO `BlockingPortal` deprecation warning.
- Frontend Node API tests: 7 passed.
- Oxlint: passed without warnings.
- TypeScript production build and Vite build: passed.
- Workspace database was queried read-only before and after tests: the Project/Chapter row snapshot hash matched; 7 projects (IDs 1–7) and 1 chapter remained.
- Local read-only smoke checks returned backend health `ok`, confirmed the character and reorder routes in OpenAPI, and received HTTP 200 from the frontend dev server.
- Interactive browser UI verification was not available because the computer-use browser connection could not be established. Browser refresh persistence therefore remains unverified in this handoff.

## Run locally

From the repository root, in separate PowerShell windows:

```powershell
.\scripts\start-backend.ps1
.\scripts\start-frontend.ps1
```

Open `http://localhost:5173`. For tests/build/lint:

```powershell
Set-Location backend
.\.venv-py314\Scripts\python.exe -m pytest -v

Set-Location ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

Use `npm.cmd` if the PowerShell execution policy blocks the `npm.ps1` shim.

## Git and data safety

- Branch: `main`.
- Latest committed checkpoint: `3a2326a` — Phase 2.1 project and chapter management.
- Phase 2.2A–2.2D work is present in the working tree and has not been committed or pushed.
- `workspace/` and `output/` are excluded from Git. Treat the SQLite database and generated/user files as user data; do not reset or replace them.
