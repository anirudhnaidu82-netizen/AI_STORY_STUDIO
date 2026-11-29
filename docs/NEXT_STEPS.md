# AI Story Studio: Next Steps

Snapshot date: 2026-11-29

## Current Position

Phase 1 is committed on `main`. Phase 2.1 (project and chapter management) is implemented and verified but remains uncommitted in the working tree. Review the current diff and preserve it before starting another module. Do not assume the Phase 1 commit contains the Phase 2.1 code.

The next planned module is **Story Outline and Screenplay Studio** (the following Phase 2 module). It is a roadmap item only; implementation has not started. Do not add screenplay generation as part of project handoff or Phase 2.1 maintenance.

## Roadmap

1. Review and approve the current Phase 2.1 working-tree changes; decide separately whether to create a local checkpoint. Do not push without explicit approval.
2. Stabilize the project/chapter data contract and agree on the outline/screenplay editing workflow before coding.
3. Design persistence for story outlines and screenplay documents, linked to a project and, where useful, a chapter. Prefer additive tables and explicit version/ordering semantics. Avoid changing existing project/chapter records.
4. Add Pydantic request/response schemas and SQLAlchemy models, then service functions and project-scoped API routes.
5. Add isolated backend tests for validation, CRUD, project ownership, ordering/version behavior, and preservation of existing projects and chapters.
6. Add typed functions to `frontend/src/services/api.ts` and build small feature components for outlining and screenplay text editing. Keep the existing dashboard and chapter workspace intact.
7. Add frontend API/component behavior tests, loading/empty/error states, and a clear save state. Build and lint after the module is wired.
8. Verify the complete workflow against a local test project and SQLite, including reload persistence. Do not generate or overwrite user project content during verification.

## Next Planned Module: Story Outline and Screenplay Studio

Recommended initial scope:

- Create, view, edit, and order outline sections/beats for a selected project.
- Provide a deliberate transition from outline material into screenplay drafting; do not silently transform or overwrite a chapter.
- Store screenplay text as user-authored data, associated with its project and optionally its chapter/outline section.
- Support ordinary manual editing first. AI-assisted generation is a separate optional provider feature and must not become a dependency of this module.
- Include validation, empty/loading/error states, save feedback, and recovery from backend errors.

Potential backend API shape (design proposal, not implemented):

- Project-scoped outline list/create/update/reorder operations.
- Project- or chapter-scoped screenplay document list/create/update operations.
- Stable IDs, explicit ordering, timestamps, and clear ownership checks.

Finalize endpoint names and payload fields from the user-approved data model before implementation; do not treat these examples as an existing contract.

## Technical Dependencies and Sequence

Existing building blocks:

- FastAPI routers and dependency-injected SQLAlchemy sessions.
- SQLAlchemy 2.0 models and Pydantic 2 request/response schemas.
- SQLite at `workspace/ai_story_studio.db`.
- A test fixture that redirects pytest to a temporary SQLite file.
- A typed React API service and Vite `/api` proxy.
- React dashboard dialogs and project/chapter workspace patterns.

Implementation sequence:

1. **Data design:** Confirm whether outlines and screenplay documents are separate entities, their relationship to chapters, and whether document revisions/history are required.
2. **Schema evolution plan:** Current startup uses `Base.metadata.create_all()`, which creates missing tables but does not migrate changed columns. For additive new tables, confirm a safe initialization plan; before altering existing tables, evaluate a migration tool such as Alembic rather than relying on `create_all()`.
3. **Backend first:** Add models/schemas/services/routes and focused pytest coverage. Keep the test database isolated and verify legacy rows are untouched.
4. **Typed frontend API:** Add only methods matching the finalized backend schemas.
5. **Editor UI:** Build outline navigation and a plain-text screenplay editor with explicit save/loading/error states. Do not introduce rich-text/editor libraries without a concrete requirement and approval.
6. **End-to-end verification:** Run backend tests, frontend tests, TypeScript build and lint; test create/edit/reload persistence using a clearly labeled temporary project.
7. **Checkpoint:** Review `git diff`, database effects, and ignored artifact rules. Commit only with user approval; do not push without approval.

## Constraints to Carry Forward

- No mandatory paid APIs, subscriptions, credits, or cloud services.
- No AI models, image generation, or video generation in this next module.
- No Docker, Redis, Celery, or unrelated infrastructure.
- Preserve user project records and media; never run destructive database or Git commands.
- Work one module at a time and stop for review before advancing beyond the approved scope.
