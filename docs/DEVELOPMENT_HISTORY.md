# AI Story Studio Development History

Snapshot date: 2026-11-29

## Phase 1 — Application foundation

Established the local-first React + TypeScript + Vite frontend, FastAPI backend, SQLAlchemy and SQLite. Added project settings, database sessions, health/project endpoints, and an isolated pytest database. Python 3.12 was installed alongside the existing Python 3.14 and is used by `backend/.venv`.

## Frontend/backend integration

Added the typed frontend API client and Vite `/api` proxy. The initial browser flow checked backend health and listed/created projects.

## Phase 2.1 — Project and chapter management

Added project detail/update behavior and chapter CRUD with project ownership and stable chapter order. Reorganized the React UI into the cinematic dark-and-gold project dashboard, project library and chapter workspace. This phase was verified and committed as `3a2326a` (`Complete Phase 2.1 project and chapter management`).

Existing project and chapter rows were retained. The current workspace database has seven projects and one chapter at the Phase 2.2D read-only check.

## Phase 2.2A — Database foundation

Added SQLAlchemy models for project-owned reusable characters, chapter-owned outline beats and scenes, and the scene-character join table. Added Pydantic schemas and registered all models before `Base.metadata.create_all()`. SQLite foreign-key enforcement and database checks protect new ownership relationships. Existing Project/Chapter model definitions were not changed.

Added isolated tests for table creation, relationships, ownership and preservation of existing-style project/chapter rows.

## Phase 2.2B — Backend APIs

Added project-scoped character CRUD; chapter-scoped outline-beat and scene CRUD; and transactional order endpoints. Services validate chapter/project ownership, scene beat links and character assignments. Reorder requests reject duplicates, missing IDs and IDs outside the requested chapter. Character deletion returns 409 while a character remains assigned to scenes.

## Phase 2.2C — Frontend Story Outline Studio

Added project-level character management and an episode workspace with Outline, Scenes and Characters tabs. Users can author and order beats/scenes, assign project characters and optionally link scenes to outline beats. Duration estimates contribute to a displayed scene total against a five-minute planning guide. Existing project/chapter workflows remain available.

Added frontend API client coverage. The frontend test setup uses Node's built-in runner and does not include a DOM/component testing framework, so component tests were not added.

## Phase 2.2D — Final integration and verification

- Backend suite: 14 passed with Python 3.12.10 and the temporary pytest SQLite database.
- Frontend API tests: 7 passed.
- Oxlint: passed without warnings.
- TypeScript and Vite production build: passed.
- API paths and payloads were reviewed against the backend routers/schemas.
- Read-only local smoke checks confirmed backend health, the new routes in OpenAPI, and HTTP 200 from the frontend dev server.
- Read-only Project/Chapter row snapshots before and after tests had the same SHA-256 digest. The workspace database still contained seven projects (IDs 1–7) and one chapter.
- Interactive browser UI verification could not be performed: the available computer-use browser connection was unavailable. Persistence across an actual browser refresh remains to be checked.
- One existing test warning remains: Starlette imports AnyIO's deprecated `BlockingPortal` alias.

## Scope not implemented

No screenplay editor, AI provider or story generation, image generation, animation, audio generation, video generation/rendering, or publishing workflow has been added. Phase 2.2 contains only manually authored outline, character and scene planning.

## Current Git state

The latest committed checkpoint is `3a2326a` on `main`. Phase 2.2A–2.2D implementation and documentation updates remain in the working tree and are not committed or pushed. Review `git status --short --branch` before any future checkpoint.
