# AI Story Studio: Next Steps

Updated: 2026-11-29

## Current position

Phases 1, 2.1 and 2.2A–2.2D are implemented. The current app supports local projects, episodes/chapters, reusable characters, story outline beats and ordered scene breakdowns. Phase 2.2 is complete from a code and automated-test perspective. Browser verification remains outstanding because the browser-control connection was unavailable during Phase 2.2D.

The latest committed checkpoint is `3a2326a` (Phase 2.1). Phase 2.2 work and current documentation updates are uncommitted. Do not commit or push without explicit approval.

## Suggested next module: Phase 2.3 — Manual Screenplay Studio

Plan before implementation:

1. Decide whether a screenplay document belongs directly to a chapter and how it relates to scenes or outline beats.
2. Decide whether draft history/autosave is needed. Start with explicit manual save unless a stronger need is agreed.
3. Design an additive persistence model and a schema evolution plan. `Base.metadata.create_all()` creates missing tables but does not migrate changed existing columns; consider Alembic before any non-additive change.
4. Add backend schemas, services, routes and tests against the isolated pytest database.
5. Add a typed frontend API and a plain-text editor with loading, error and save feedback. Preserve the current project, character, outline and scene workflows.
6. Verify reload persistence using only temporary project data or an isolated database.

Keep screenplay content user-authored. Do not silently convert outlines or scenes into screenplay text. AI-assisted drafting is a separate optional future module, not a dependency of a manual editor.

## Later production capabilities

The long-term objective includes consistent characters, storyboards, 2D animation, narration, music, sound effects, subtitles and video export. None of those generation or rendering capabilities is implemented yet. Before selecting models or tools, review licenses, local hardware needs and whether any feature would require a paid/cloud dependency. Do not introduce mandatory subscriptions or paid APIs.

## Current limitations to keep in view

- No schema migration framework is installed; additive tables are handled by startup `create_all()`.
- No frontend DOM/component test framework is installed. The current frontend tests cover the API client.
- Browser-based end-to-end verification should be completed when browser control is available.
- Outline/scene durations are estimates only; five minutes is a guide, not an enforced episode length.
- Do not test against or replace `workspace/ai_story_studio.db`; backend pytest is configured to use a temporary SQLite file.
- Preserve existing project, chapter and character records. Character deletion is explicitly blocked while it is assigned to a scene.
