# AI_STORY_STUDIO
Open-source AI-powered story and cinematic video production studio.

## Phase 1 Local Setup

### Backend

Use Python 3.12. The virtual environment and dependencies are already set up under `backend/.venv`.

```powershell
.\scripts\start-backend.ps1
```

The API is available at `http://127.0.0.1:8000` and health status is at `http://127.0.0.1:8000/api/health`.

Run backend tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend

```powershell
.\scripts\start-frontend.ps1
```

Open `http://localhost:5173`.

### Build and lint

```powershell
cd frontend
npm run build
npm run lint
```

## Data Locations

- User projects and local data: `workspace/`
- Generated files and media: `output/`
- Source code: `backend/`, `frontend/`, `modules/`

The `workspace/` and `output/` directories are excluded from Git.
