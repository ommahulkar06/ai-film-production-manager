# STATE.md — FilmGPT

## Current Wave
Wave 6 — Feature simplification and verification (complete)

## Status
- The app now exposes exactly six features: Dashboard, Projects, FilmGPT Assistant,
  Screen Breakdown, Budget Estimator, and Final Production Pack, plus Settings.
- Six unwanted features were removed from the UI and API: Script Studio, Production &
  Cast Management, Camera Planner, Continuity Checker, Multilingual Studio, and AI
  Quality Evaluation. Visual Storyboard also left the UI.
- Database models/tables and migrations were preserved. No project data was dropped.
- `backend/.env` remains quarantined outside the repo. It was never read, logged, or
  committed. Treat any previously exposed key as compromised and rotate it externally.

## Implemented

### Wave 5 — Verification & docs (prior)
- LangChain Gemini provider, LangGraph workflow, persistent assistant, deployment docs.

### Wave 6 — Feature simplification
- Backend routers mounted: dashboard, projects, scripts, breakdown, budget, pack,
  assistant, jobs. Removed: continuity, evaluation, export (old), production, rag,
  storyboard, translations.
- New services:
  - `breakdown_service.py` — validates and persists structured scenes; live-mode failures
    raise `BreakdownError`, demo mode derives scenes from the submitted screenplay.
  - `budget_service.py` — deterministic INR line items, contingency, low/high tiers,
    custom confirmed expenses, advisory suggestions.
  - `pack_service.py` — readiness from persisted screenplay/scenes/budget and assembly.
- `production_graph.py` reduced to three steps: validate artifacts → assemble data →
  mark READY.
- `export_service.py` now emits PDF and JSON only.
- Schemas pruned to retained features; removed shot/camera/schedule/cast/storyboard/
  translation/continuity/evaluation/RAG schemas.
- `scripts.py` and `projects.py` now serve real screenplay and dashboard data.
- Assistant context and confirmation flow updated to the Final Production Pack.
- Demo seeder now creates only a project and screenplay (no fake scenes/scores).

### Frontend
- `Sidebar.tsx` lists only Dashboard, Projects, FilmGPT Assistant, Screen Breakdown,
  Budget Estimator, Final Production Pack, and Settings.
- `app/page.tsx` is a DB-backed portfolio dashboard using `/api/dashboard`.
- `app/projects/[id]/page.tsx` loads project, dashboard, script, scenes, budget, and
  readiness, and renders Overview, Scenes (breakdown), Budget, and Final Pack tabs.
- Deleted obsolete tabs: ScriptTab, CameraTab, ContinuityTab, EvaluationTab,
  ProductionTab, StoryboardTab, TranslationsTab, and `ui/PipelineModal`.
- Rewritten `OverviewTab`, `ScenesTab`, `BudgetTab`, `ExportTab`.
- `Navbar.tsx` no longer injects fake project/demo values.
- `Settings` is read-only real `/api/health` status.
- New-project flow no longer inserts a fabricated sample screenplay.
- Assistant conversation rename added; suggestion copy updated for the 3-step pack.

## Verification Evidence
- Backend: `26 passed, 1 skipped` (live Gemini opt-in skipped) with temp SQLite and demo
  mode.
- Frontend `npx tsc --noEmit`: clean.
- Frontend `npm run build`: succeeds; routes `/`, `/projects`, `/projects/[id]`,
  `/projects/new`, `/assistant`, `/settings`.
- Removed API routes asserted to return `404` in `backend/tests/test_api.py`.
- Pack workflow reports `current_step == 3`, `total_steps == 3`, `status == ready` for
  complete projects.
- Readiness requires screenplay, scenes, budget line items, and reconciled arithmetic.

## Deployment Status (live as of 2026-12-02)
- Backend deployed on Render (free tier):
  `https://ai-film-production-manager.onrender.com`.
- Frontend deployed on Vercel:
  `https://frontend-plum-eta-74.vercel.app`.
- Render Free is ephemeral: SQLite data, checkpoints, and uploads reset on restart.
- Deploy path: push to `main`; Vercel dashboard redeploy triggers email 2FA.

## Known Issues / Follow-ups
- Next.js 16.4.0 build emits a security advisory recommending
  `next upgrade --agent=security`; upgrade is pending user approval.
- SQLite + `AsyncSqliteSaver` is single-node/local only.
- No multi-user auth/RBAC.
- Assistant is read-only; it cannot mutate project data directly.
- Legacy feature tables exist in the database but are no longer exposed by API or UI.

## Next Action
1. Commit the verified tree, excluding `.env`, databases, archives, and generated
   artifacts.
2. Push to `main` to redeploy.
3. Rotate the previously exposed Gemini key out-of-band if it has not been rotated.
4. Decide whether to run the recommended Next.js security upgrade in a worktree.
