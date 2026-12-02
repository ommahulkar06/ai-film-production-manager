# PLAN.md — Simplification Execution Plan

## Ground Rules
- Inspect before changing; preserve the nested extracted copy and user files.
- Never read, log, expose, or commit `backend/.env`.
- Tests run in demo mode against a disposable SQLite database.
- Commit only after backend tests, frontend typecheck, and frontend build pass.

## Phase 1 — Audit and Scope
1. Map frontend routes/components and backend routers/services.
2. Identify code exclusive to removed features and code shared with retained features.
3. Record the retained/removed split in `.gsd/SPEC.md`.

## Phase 2 — Backend Simplification
1. Mount only retained routers: projects, dashboard, scripts, breakdown, budget, pack,
   jobs, assistant.
2. Delete exclusive routers/services: camera plan, production/cast, storyboard,
   continuity, translations, evaluation, RAG inspector, old export.
3. Keep all SQLAlchemy models and tables; add no destructive migrations.
4. Rewrite the demo seeder to create only the project + script (no fake generated assets).
5. Make `LLMAnalyzer` strict in live mode; use the actual script for deterministic
   demo-mode analysis and label it.

## Phase 3 — Retained Features
1. Dashboard: global DB-backed stats, recent projects, recent jobs, quick links.
2. Projects: CRUD remains; delete confirmation in UI; no sample-script injection.
3. Screen Breakdown: run/persist structured analysis, list and edit scenes.
4. Budget Estimator: deterministic calculation endpoint, custom expense CRUD,
   separated AI suggestion endpoint, PDF/JSON export.
5. Final Production Pack: readiness endpoint, LangGraph validation/assembly job,
   READY only on full success, PDF + JSON export.
6. Assistant: keep existing behaviour; update production-pack wording and suggestions.
7. Settings: real health/provider status only.

## Phase 4 — Frontend Simplification
1. Sidebar/Navbar contain only retained links; remove fake demo/active-project defaults.
2. Dashboard, project detail, and project list render real data only.
3. Rebuild Screen Breakdown, Budget, and Final Production Pack tabs.
4. Remove exclusive components and API client methods/types.
5. Remove the old pipeline modal.

## Phase 5 — Verification
1. Update/extend pytest coverage for breakdown, scene editing, budget, pack, export.
2. Run `python -m pytest` in demo mode.
3. Run `npx tsc --noEmit` and `npm run build`.
4. Smoke-test the FastAPI routes with `TestClient`.
5. Update README and `.gsd/STATE.md`, then commit.
