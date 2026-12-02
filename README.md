# AI Story Studio

AI Story Studio is a local-first workspace for planning cinematic stories. The current application manages story projects, episodes, reusable characters, outline beats and scene breakdowns. It does not yet generate scripts, images, animation, audio or finished video.

## Current workflow

1. Create or open a project (a story or series).
2. Add chapters for its episodes.
3. Open an episode's Story Studio to write and order outline beats, then create and order scenes.
4. Manage project characters and assign them to scenes across episodes.
5. Add optional duration estimates; scene totals are shown against a five-minute planning target.

All story records are user-authored and stored locally. Character profiles can be reused across episodes. A character assigned to a scene cannot be deleted until it is unassigned. Screenplay editing and all AI/media generation are future work.

## Documentation

- [Project handoff](docs/PROJECT_HANDOFF.md): current architecture, database, API and workflow.
- [Development history](docs/DEVELOPMENT_HISTORY.md): completed phases and verification.
- [Next steps](docs/NEXT_STEPS.md): future roadmap and current limitations.
- [Phase 1 foundation notes](docs/PHASE_1.md)

## Run locally

Python 3.12.10 configured in the original backend virtual environment is no longer installed. The working replacement environment uses the available Python 3.14 runtime at `backend/.venv-py314` and contains only packages from `backend/requirements.txt`.

Start the backend from the repository root:

```powershell
.\scripts\start-backend.ps1
```

Start the frontend in another PowerShell window:

```powershell
.\scripts\start-frontend.ps1
```

Open `http://localhost:5173`. The frontend proxies `/api` requests to FastAPI at `http://127.0.0.1:8000`.

## Verify

Backend tests use a temporary SQLite database:

```powershell
Set-Location backend
.\.venv-py314\Scripts\python.exe -m pytest -v
```

Frontend checks (use `npm.cmd` in PowerShell when script execution policy blocks `npm.ps1`):

```powershell
Set-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

## Local data

- Application database and user projects: `workspace/ai_story_studio.db`
- Future generated media: `output/`

Both directories are excluded from Git. Do not replace the workspace database. SQLite tables are created additively at application startup; `create_all()` is not a schema migration system for changing existing columns.

## Episode production foundation

Episode 1 production data lives in `episodes/ep01/episode.json`, validated by `backend/app/schemas/episode_production.py`. The read-only `GET /api/production/ep01` endpoint returns the episode, asset properties, readiness, and validation issues for the dashboard. Asset paths are repository-relative and checked to remain inside the repository. Existing media is referenced in place; it is not copied into the episode folders.
