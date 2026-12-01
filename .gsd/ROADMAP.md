# ROADMAP.md — FilmGPT

## Wave 1 — Audit & Specification (current)
- [x] Inspect repo, git state, configs, tests, key backend/frontend flows
- [x] Create `.gsd/SPEC.md` (FINALIZED) and `.gsd/ROADMAP.md`
- [ ] Write concise audit report (`.gsd/AUDIT.md`) covering security, architecture, reliability gaps
- [ ] Establish baseline test/build evidence

## Wave 2 — LangChain Integration
- [ ] Add LangChain dependencies (langchain-core, langchain-google-genai, etc.) with pinned/compatible versions
- [ ] Implement Gemini LangChain adapter behind existing `LLMProvider` interface; reuse settings
- [ ] Add structured output via Pydantic schemas / `with_structured_output`; validate before DB
- [ ] Add streaming chat support and model/usage metadata capture
- [ ] Fix provider reliability: no blocking sleep in async, no mutable cross-request cache leak, transparent fallback/errors
- [ ] Add mocked unit tests for provider/prompt/structured output/errors

## Wave 3 — LangGraph Integration
- [ ] Define serializable `FilmProductionState` and graph node boundaries
- [ ] Implement LangGraph nodes calling existing services (no business-logic rewrite)
- [ ] Wire graph into production-pack API; preserve job polling/frontend contract
- [ ] Persist `GenerationJob` progress/errors; add conditional routing, limited retries, checkpoint strategy
- [ ] Add mocked LangGraph/pipeline tests (construction, transitions, failures, retries, checkpoint/resume)

## Wave 4 — FilmGPT Chat
- [ ] Add conversation/message DB models, schemas, and APIs (create/list/get/send/stream/regenerate)
- [ ] Implement film-production-aware assistant with controlled tool/service routing and confirmation for expensive jobs
- [ ] Build `/assistant` ChatGPT-style UI with persistence, streaming, copy/regenerate, errors/loading
- [ ] Integrate with existing project/production capabilities safely

## Wave 5 — Hardening, Verification, Docs
- [ ] Security pass: env-driven CORS, no secrets in logs/frontend, `.env.example`, archive exclusions
- [ ] Fix readiness/evaluation hardcoding/reporting; transparent model/fallback metadata
- [ ] Run backend tests, frontend lint/build; add missing tests
- [ ] Update README, `.gsd/STATE.md`, final report/checkpoint
