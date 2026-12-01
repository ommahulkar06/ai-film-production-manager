# STATE.md — FilmGPT

## Current Wave
Wave 5 — Verification & Documentation (complete)

## Status
- Waves 2–5 implemented: LangChain Gemini provider, LangGraph production graph,
  persistent FilmGPT assistant, frontend `/assistant` UI, honest pipeline modal, docs.
- `backend/.env` remains quarantined outside the repo. It was never read, logged, or
  committed. Treat any previously exposed key as compromised and rotate it externally.
- Git repository has no commits yet; the working tree is untracked and ready for the
  first verified commit.

## Implemented
### Wave 2 — LangChain / providers
- Pinned `langchain-core==1.8.5`, `langchain-google-genai==4.5.3`,
  `langgraph==1.2.25`, `langgraph-checkpoint-sqlite==3.1.3`.
- `LLMProvider` extended with `LLMTextResult`, `LLMStreamChunk`, `LLMUsage`, streaming,
  and provenance; `errors.py` adds an error taxonomy.
- `GeminiLLMProvider` uses async `ChatGoogleGenerativeAI`, structured output with schema
  validation, usage metadata, sanitized errors, bounded transient retries (max 2), and no
  quota retry loops. No mutable screenplay cache. Providers are created per request.
- Demo, OpenAI-compatible, and fine-tuned providers updated for the new contract.
- `ScreenplayEngine`, `CameraPlanner`, and `EvaluationEngine` now compute real results /
  metrics; demo fallbacks are explicit and labeled.

### Wave 3 — LangGraph pipeline
- `production_graph.py` implements 12 nodes:
  `load → analyze → enhance → breakdown → camera → schedule → budget → translate →
  storyboard → continuity → evaluate → finalize`.
- Serializable `FilmProductionState`, `AsyncSqliteSaver` checkpoints, conditional failure
  routing, `RetryPolicy`, per-node short-lived DB sessions, persisted `GenerationJob`
  progress, computed readiness, and persisted `result_payload`.
- `PipelineOrchestrator` is a thin facade over `run_production_graph`.
- Persistence/API fixes: Conversation/Message models, SQLite `PRAGMA foreign_keys=ON`,
  `.scalars().first()` for evaluations/budgets, real stored translations, upload size
  enforcement, 400 on missing script, env-driven CORS, health metadata, honest demo seed
  readiness (0, not a fake score).

### Wave 4 — FilmGPT assistant
- Backend `assistant_service.py`: persistent conversations/messages, bounded project
  context, SSE streaming, regenerate, production-intent confirmation.
- `api/v1/assistant.py`: CRUD, send, stream, regenerate, and
  `/api/assistant/actions/production-pack` confirmation endpoint; mounted under `/api`.
- Frontend `/assistant`: ChatGPT-style layout, history sidebar, project context selector,
  streaming with stop, copy, regenerate, error/fallback labels, and explicit cost
  confirmation before running the production pack.
- `Sidebar`/`Navbar`/metadata updated to FilmGPT.
- `PipelineModal` no longer simulates progress or success on trigger/poll failures. It
  stops after 3 consecutive polling failures and reports the real unknown state.

### Wave 5 — Verification & docs
- README rewritten with architecture, setup, configuration, API routes, testing, honest
  reporting, and limitations.
- `.env.example` aligned with the default model and documents
  `LANGGRAPH_CHECKPOINT_DB`. `LANGGRAPH_CHECKPOINT_DB` is now a real settings field so it
  can be set from `.env`.

## Deployment Status (live as of 2026-12-02)
- Backend deployed on Render (free tier) at
  `https://ai-film-production-manager.onrender.com`; `GET /api/health` returns
  HTTP 200 with `{"status":"healthy", ...}`, `demo_mode:false`,
  `llm_configured:true`, `assistant_enabled:true`.
- Backend startup crash fixed: pydantic-settings strict JSON decoding rejected the
  stored `CORS_ORIGINS` value. Settings now use lenient parsing (JSON array or
  comma-separated string) and accept env-provided lists without strict JSON decode.
- Backend env on Render (free tier): `CORS_ORIGINS=["https://frontend-plum-eta-74.vercel.app"]`,
  `DEMO_MODE=false`, `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-2.5-flash`,
  `DATABASE_URL=sqlite+aiosqlite:///./film_production.db`,
  `LANGGRAPH_CHECKPOINT_DB=./film_production.checkpoints.db`,
  `STORAGE_PATH=./storage`.
- Frontend deployed on Vercel at `https://frontend-plum-eta-74.vercel.app`; `/assistant`
  is live and served as a static route; latest production build inlines
  `NEXT_PUBLIC_API_URL=https://ai-film-production-manager.onrender.com/api`.
- Deployed smoke checks passed: backend `/api/health`, `/api/assistant/conversations`,
  `/api/projects` all return HTTP 200.

## Deployment Prep
- Added `render.yaml` (FastAPI free web service, health check, production env
  defaults) and `DEPLOY.md` (Vercel + Render runbook).
- Added `frontend/.env.production.example` and a README deployment section.
- User selected Render Free (ephemeral data) and browser-guided setup.

## Verification Evidence
- Backend: `25 passed, 1 skipped` (live Gemini opt-in skipped) with a temp SQLite DB and
  demo mode.
- End-to-end demo graph smoke: job reached 100%, readiness computed, `result_payload`
  persisted, 4 scenes / 16 shots / 6 storyboards / 2 translations.
- Frontend `npx tsc --noEmit`: clean.
- Frontend `npm run build`: succeeds; `/assistant` is generated as a static route.
- `npm run lint`: new assistant/pipeline/API/type code is clean. Legacy components still
  contain pre-existing `any`/escaped-entity warnings and errors unrelated to this work.

## Known Issues / Follow-ups
- Next.js 16.4.0 build emitted a security advisory and recommended `next upgrade
  --agent=security`; upgrade is pending user approval.
- SQLite + `AsyncSqliteSaver` is single-node/local only; distributed deployments need a
  shared checkpointer and external queue.
- No multi-user auth/RBAC.
- Assistant is read-only; it cannot mutate project data directly.
- Legacy frontend lint findings remain in untouched components.

## Next Action
1. Review and commit the verified tree, excluding `.env`, databases, archives, and
   generated artifacts.
2. Rotate the previously exposed Gemini key out-of-band if it has not been rotated.
3. Decide whether to run the recommended Next.js security upgrade in a worktree.
4. Optional: move to Render paid tier with persistent disk for production data.
