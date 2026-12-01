# PLAN.md — FilmGPT Execution Plan

## Ground Rules
- Preserve the extracted project, existing APIs, and user data.
- Never read, log, expose, or commit `backend/.env`; it has been quarantined outside the repo.
- Tests run with `DEMO_MODE=true`, a temporary database, and no live Gemini calls unless `RUN_GEMINI_LIVE_TEST=true`.
- Commit only after backend tests and frontend lint/build pass.

## Wave 2 — LangChain Gemini Provider
1. Add pinned `langchain-core`, `langchain-google-genai`, `langgraph`, and `langgraph-checkpoint-sqlite` dependencies.
2. Extend the existing `LLMProvider` abstraction with optional result metadata and streaming chunks while keeping `generate_text`, `generate_structured`, and `model_name` compatible.
3. Replace the direct `google-genai` implementation with `ChatGoogleGenerativeAI`.
4. Remove the cross-request screenplay cache, blocking sleeps, invented fallback model IDs, and unbounded retry loops.
5. Add error classification, conservative transient retries, transparent demo fallback, usage metadata, and per-call telemetry.
6. Validate structured analysis through the existing Pydantic schema and avoid asking one request to produce both analysis and a screenplay.

## Wave 3 — LangGraph Pipeline
1. Define a serializable `FilmProductionState`; store only primitives, dictionaries, and lists.
2. Implement graph nodes that call existing services and use short-lived DB sessions.
3. Preserve the 10-step job/UI contract while using distinct graph nodes.
4. Add conditional failure routing, limited DB-transient retries, job progress/error persistence, and SQLite checkpointing.
5. Compute production readiness from artifact completeness and evaluation output instead of hardcoded values.
6. Persist the final graph result and AI metadata to `GenerationJob.result_payload`.
7. Add direct graph tests for success, failure, and serialization.

## Wave 4 — FilmGPT Assistant
1. Add `Conversation` and `Message` persistence models and Pydantic contracts.
2. Add conversation CRUD, non-streaming send, SSE streaming, regenerate, and confirmed production-pack actions.
3. Provide film-production-aware prompts plus bounded project context; never expose SQL, shell, filesystem, or secrets.
4. Require explicit confirmation before starting an expensive production job.
5. Add a ChatGPT-style `/assistant` route with history, streaming, copy, regenerate, confirmation, loading, and error states.
6. Add navigation links and isolated API tests.

## Wave 5 — Verification & Documentation
1. Update `.env.example`, README, and `.gsd/STATE.md`.
2. Run the full backend test suite against disposable storage.
3. Run frontend lint and production build.
4. Verify no secret, database, archive, or generated artifact is staged.
5. Commit the verified result if Git is available.
