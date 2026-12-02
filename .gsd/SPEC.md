# SPEC.md — FilmGPT Simplified Production Manager

## Status: ACTIVE

## Objective
Simplify the existing FilmGPT application to six working features and remove the six
unwanted features, without rebuilding from scratch or destroying saved data.

## Retained Features
1. **Dashboard** — portfolio overview backed by real database records.
2. **Projects** — create, list, open, update, and delete projects (with confirmation).
3. **FilmGPT Assistant** — persistent conversations, streaming, copy, regenerate,
   project context, and real errors.
4. **Screen Breakdown** — Gemini + LangChain Pydantic structured output, validation,
   editable/persisted scenes, and real error handling.
5. **Budget Estimator** — deterministic INR ₹ arithmetic, custom confirmed expenses,
   AI suggestions clearly separated from confirmed costs, persistence and export.
6. **Final Production Pack** — LangGraph workflow over actual saved project, screenplay,
   breakdown, and budget data; READY only after every required step succeeds; PDF + JSON export.
7. **Settings** — read-only, real system/provider status (no fake save).

## Removed Features (UI + exclusive code)
- Script Studio (screenplay enhancement/analysis UI)
- Production & Cast Management
- Camera Planner
- Continuity Checker
- Multilingual Studio
- AI Quality Evaluation
- Visual Storyboard (not in the retained feature list; removed from UI)

## Hard Requirements
- Preserve all database tables and existing project records. Never drop tables or delete data.
- Gemini keys remain server-side only.
- Never display fabricated AI answers, scores, success states, or statistics.
- Screen Breakdown uses the existing `LLMProvider` abstraction (`ChatGoogleGenerativeAI`)
  with `StructuredScriptAnalysis` validation.
- Final Production Pack must fail clearly and leave the project NOT ready when any
  required artifact is missing or invalid.
- Tests use mocked/demo providers by default; live Gemini is opt-in only.
- Backend tests, frontend typecheck, and frontend production build must pass.

## Acceptance Criteria
- Sidebar contains exactly: Dashboard, Projects, FilmGPT Assistant, Screen Breakdown,
  Budget Estimator, Final Production Pack, Settings.
- Removed feature routes/endpoints return 404 (not mounted).
- Breakdown persists scenes and supports editing.
- Budget totals are reproducible arithmetic; custom items recompute totals.
- Pack readiness is computed from real saved data; export JSON and PDF use saved data.
- No hardcoded dashboard/budget/quality values are rendered as real data.
