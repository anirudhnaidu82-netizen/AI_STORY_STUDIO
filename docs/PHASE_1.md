# Phase 1 Foundation

Phase 1 provides the local application foundation:

- React + TypeScript + Vite frontend shell
- FastAPI backend
- SQLite database stored in `workspace/ai_story_studio.db`
- Health and project foundation APIs
- Modular source directories
- No AI provider or media-generation integration

User projects and media remain outside source control in `workspace/` and `output/`.
