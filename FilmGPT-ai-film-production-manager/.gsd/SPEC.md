# SPEC.md — FilmGPT / AI Film Production Manager

## Status: FINALIZED

## Objective
Evolve the existing AI Film Production Manager into **FilmGPT**: a reliable, ChatGPT-like film production assistant that preserves existing project/production features while adding LangChain-based Gemini integration, LangGraph-orchestrated production workflows, and a persistent assistant chat experience.

## Scope

### In Scope
- Preserve existing FastAPI + SQLAlchemy async backend, Next.js frontend, project/script/production/budget/storyboard/translation/continuity/evaluation/export flows.
- LangChain Gemini integration through existing provider/config abstraction (`LLM_PROVIDER`, `LLM_API_KEY`/`GEMINI_API_KEY`, `LLM_MODEL`).
- Structured screenplay analysis using Pydantic schemas and validated outputs.
- LangGraph orchestration for the full production pipeline, with serializable state, progress persistence to `GenerationJob`, error routing, retries for transient failures, and checkpointing strategy.
- ChatGPT-style `/assistant` UI with server-persisted conversations/messages, streaming responses, conversation history, copy/regenerate, and film-production-aware assistant behavior.
- Security hardening: no frontend secrets, safe `.env.example`, env-driven CORS, no credential logging, transparent fallback behavior.
- Automated tests (mocked by default; live Gemini opt-in only) and documentation updates.

### Out of Scope
- Full rewrite or framework migration.
- Fine-tuning a model or claiming fine-tuned behavior.
- Multi-user auth/enterprise RBAC beyond existing project model.
- Production-grade distributed queue/checkpoint infra beyond documented SQLite-appropriate approach.

## Functional Requirements & Acceptance Criteria

1. **Existing features preserved**
   - AC: Project CRUD, script upload/text, enhance/analyze, production-pack trigger/status, dashboard, budget/schedule/storyboard/translation/continuity/evaluation/export endpoints still work; frontend builds.

2. **LangChain Gemini provider**
   - AC: Gemini accessed via LangChain `ChatGoogleGenerativeAI` (or verified current equivalent) behind existing `LLMProvider` interface; config uses existing settings; no second Gemini config system; async/streaming supported where used.

3. **Structured output validation**
   - AC: Screenplay analysis reuses/extends existing Pydantic schema (`StructuredScriptAnalysis`); invalid LLM output is handled safely; validated data only reaches persistence.

4. **LangGraph production pipeline**
   - AC: Full production pack is orchestrated by LangGraph graph/nodes using existing services; state is serializable; `GenerationJob` progress/errors updated; failures route/report clearly; retries limited for transient errors; checkpoint/resume strategy implemented/documented.

5. **FilmGPT chat assistant**
   - AC: `/assistant` route provides ChatGPT-style UI (sidebar, history, new chat, messages, composer, streaming, copy, regenerate, loading/error states). Conversations/messages persist in DB and survive refresh.

6. **Film-production-aware assistant**
   - AC: System prompt defines FilmGPT role; assistant can answer film-production questions and invoke controlled backend production capabilities; no arbitrary SQL/shell/filesystem execution; expensive jobs require confirmation.

7. **Correctness & reliability**
   - AC: No mutable cross-request screenplay cache leak; no blocking sleep in async provider paths; real model/fallback metadata visible; demo fallback never misreported as live success; exhausted quota not retried endlessly; failed jobs not marked ready; readiness score is documented/reproducible heuristic, not “accuracy”.

8. **Security**
   - AC: No API key in frontend; `.env.example` has placeholders only; `.env` untouched; CORS from env settings; secrets excluded from logs/archives.

9. **Testing & docs**
   - AC: Automated tests cover LangChain/provider, LangGraph/pipeline, chat endpoints/persistence/streaming, key existing flows; normal tests mock LLM calls; frontend lint/build pass; README updated with architecture, setup, LangChain/LangGraph, testing, quota/fallback, limitations.

## Constraints
- Work inside existing repo; inspect before changing.
- Follow SPEC → PLAN → EXECUTE → VERIFY → COMMIT.
- Small verifiable phases; preserve working behavior.
- No unnecessary dependencies/architecture.
