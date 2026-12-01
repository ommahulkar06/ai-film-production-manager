# Audit Report — FilmGPT (Wave 1)

## Scope
Targeted audit of existing FastAPI/Next.js film production manager before LangChain/LangGraph/chat refactor. Based on code inspection and baseline test run (see Verification).

## Architecture Map (current)
- **Backend**: FastAPI (`app/main.py`), async SQLAlchemy/aiosqlite (`app/db/session.py`), Pydantic schemas (`app/schemas/__init__.py`), models in `app/models/__init__.py`. API v1 router aggregates projects/scripts/production/translations/storyboard/continuity/evaluation/export/jobs/rag.
- **AI layer**: `LLMProvider` ABC + factory; `GeminiLLMProvider` uses `google.genai` directly (not LangChain), singleton cached in factory. Demo/OpenAI/fine-tuned providers exist. `LLMAnalyzer` does structured analysis with repair/fallback; `ScreenplayEngine` enhances; `PipelineOrchestrator` runs 10-step sequential pipeline in background task, updates `GenerationJob`.
- **Frontend**: Next.js App Router, TypeScript, Tailwind v4-ish styling, `src/lib/api.ts` fetch wrapper, dashboard/project pages, tab components, `PipelineModal` polls jobs.
- **Persistence**: SQLite file `backend/film_production.db`; no conversation/chat models. Generation jobs stored.

## Findings

### Security (P0/P1)
- **P0 - Credential exposure risk**: `backend/.env` exists locally (non-empty). Must never be read/logged/committed; treat any previously exposed key as compromised and rotate outside repo. Added `backend/.env.example` placeholders.
- **P1 - CORS**: `main.py` hardcodes localhost origins + `allow_origin_regex` for localhost/127.0.0.1 and merges `settings.CORS_ORIGINS`; credentials allowed, methods/headers `*`. Should be env-driven and restricted for non-dev.
- **P1 - Secrets/logging**: Gemini provider sanitizes API key in error strings - good. Need audit to ensure no other logs/print expose secrets.
- **P2 - Archive/artifacts**: `ai-film-production-manager.zip`, `test_export.pdf/zip`, `backend/film_production.db`, `frontend/tsconfig.tsbuildinfo` present in repo; `.gitignore` covers some but repo is uncommitted - ensure they are not committed.

### Correctness/Reliability (P0/P1)
- **P0 - Cross-request cache leak**: `GeminiLLMProvider._cached_enhanced_screenplay` is instance state; factory caches singleton `_gemini_instance`. Cached screenplay can leak across projects/concurrent requests and cause stale/wrong data. `generate_text` returns cached when prompt contains "screenplay"/"enhance" - dangerous.
- **P0 - Blocking call in async**: `GeminiLLMProvider` uses `time.sleep(1)` in retry loops inside async methods; blocks event loop.
- **P1 - Silent demo fallback**: Gemini/OpenAI providers fall back to demo on missing key/errors; model name reports "Demo Mode Active" but pipeline/jobs may report success/ready. `PipelineOrchestrator` sets project `status="ready"`, `production_readiness=94.0` on completion even if demo/fallback used. Need transparent failure/fallback metadata.
- **P1 - Hardcoded readiness/quality**: `pipeline_orchestrator.py` hardcodes readiness 94.0; `demo_seeder.py` hardcodes scores; `EvaluationEngine` has fixed script/storyboard scores and heuristic weights - acceptable if documented as heuristic, but must not be labeled "accuracy" or "production readiness" without definition. `project.production_readiness` overwritten.
- **P1 - Duplicate LLM requests**: `ScreenplayEngine.enhance_screenplay` calls LLM; `LLMAnalyzer` also augments prompt to request `enhanced_screenplay` and Gemini caches it - hacky coupling. Pipeline calls analyze then enhance; with Gemini cache may avoid second call, but behavior is implicit/fragile.
- **P1 - Model/fallback transparency**: Job/result payload lacks model used, fallback reason, provider metadata. `GenerationJob.result_payload` unused.
- **P2 - Retry/quota handling**: Retries on any exception 2 attempts * candidate models; no distinction for auth/quota exhausted/rate limit/unavailable/transient. Quota exhaustion may be retried repeatedly across candidates.
- **P2 - Job failure handling**: Background task catches exception and marks job failed - OK. But pipeline has no granular stage recovery/checkpoint; long run lost on failure.

### Architecture/Tech Debt
- **P1 - No LangChain/LangGraph**: Required by spec; current implementation is custom provider + sequential orchestrator.
- **P1 - No chat/conversation models/APIs**: `/assistant` not present; no persistence/streaming chat.
- **P2 - Provider interface mismatch**: `LLMProvider.generate_structured` returns `Dict[str, Any]`; no streaming method; no usage metadata. Factory returns singleton Gemini instance.
- **P2 - DB schema/migrations**: Uses `create_all`; no Alembic. Adding chat tables requires careful init.
- **P2 - Frontend API/error handling**: `PipelineModal` simulates progress on polling/network errors and can falsely show completion - masks real failures. `fetchJson` throws but many components have ad-hoc handling.
- **P2 - Duplicate/unused code**: `RAG`/finetuned/openai/embedding/image/speech/translation providers present; some may be unused in UI. `FileExtractor`, `demo_seeder` seed on startup - useful but heavy.
- **P3 - Config**: `LLM_MODEL` default `gemini-2.5-flash` in config but Gemini provider defaulted to `gemini-3.8-flash` and fallback candidates include `gemini-3.1-flash-lite`, `gemini-3.5-flash` - likely invalid/unverified. Needs verified model strategy.

### Testing gaps
- Existing tests: `test_api.py`, `test_advanced.py`, `test_budget.py`, `test_preprocessor.py`. They rely on app lifespan/seeding/demo mode; may be slow/flaky. No LangChain/LangGraph/chat tests. No frontend tests. No explicit guarantee of no live Gemini calls (depends on settings/env).

## Baseline Verification (to capture)
- Backend pytest: pending run.
- Frontend lint/build: pending.

## Prioritized Fix Plan
1. **Wave 2**: Replace Gemini provider internals with LangChain `ChatGoogleGenerativeAI`, remove mutable cache/blocking sleep, add structured output/streaming, model metadata, explicit error types, transparent fallback. Keep `LLMProvider` interface compatible.
2. **Wave 3**: LangGraph state graph wrapping existing services; job progress/checkpoint/error routing; remove hardcoded readiness on failure.
3. **Wave 4**: Chat models/endpoints/streaming UI.
4. **Wave 5**: CORS env config, readiness calculation, tests, docs, cleanup.
