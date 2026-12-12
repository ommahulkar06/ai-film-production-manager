# FilmGPT — AI Film Production Manager

FilmGPT turns a screenplay into a structured, verified production package. The app has a
deliberately small surface: six working features built on the existing Gemini, LangChain,
LangGraph, FastAPI, Next.js, and SQLAlchemy stack.

## Features

| Feature | What it does |
| --- | --- |
| **Dashboard** | Portfolio view read from real project, scene, and budget records |
| **Projects** | Create and open projects |
| **FilmGPT Assistant** | Persistent Gemini chat grounded in the selected project |
| **Screen Breakdown** | Gemini + LangChain Pydantic structured output, persisted and editable scenes |
| **Budget Estimator** | Deterministic INR arithmetic, confirmed custom expenses, advisory AI suggestions |
| **Final Production Pack** | Validates saved data, then exports the dossier as PDF and JSON |

A project is only marked **READY** after the saved screenplay, scene breakdown, and budget
all validate, and the budget arithmetic reconciles.

Demo mode is fully deterministic and explicitly labelled. When no valid Gemini key is
configured, results are never presented as live model success.

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- npm

### 1. Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# edit .env and add your Gemini key + model
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- API: <http://localhost:8000>
- Swagger docs: <http://localhost:8000/api/docs>
- Health: <http://localhost:8000/api/health>

### 2. Frontend (Next.js 16)

```bash
cd frontend
npm install
npm run dev
```

- App: <http://localhost:3000>
- Assistant: <http://localhost:3000/assistant>

If the backend is not on `http://localhost:8000/api`, set
`NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

---

## Deployment

FilmGPT deploys as two services:

- **Vercel** for the Next.js frontend (`frontend/`)
- **Render** for the FastAPI backend (`backend/`)

The repository includes `render.yaml` for the backend, `frontend/vercel.json`,
and a complete step-by-step guide in [`DEPLOY.md`](./DEPLOY.md).

The included blueprint uses Render's **free** tier, so SQLite data, checkpoints, and
uploaded files reset when the service restarts or redeploys. For persistent data, upgrade
to a paid Render instance with the disk configuration documented in `DEPLOY.md`.
Never commit real secrets; set `GEMINI_API_KEY` and `CORS_ORIGINS` in the Render
dashboard, and `NEXT_PUBLIC_API_URL` in Vercel.

---

## Configuration

All backend configuration lives in `backend/app/core/config.py` and is read from
`backend/.env` (or environment variables). Start from `.env.example`; it contains
placeholders only.

| Variable | Purpose |
| --- | --- |
| `LLM_PROVIDER` | `gemini` (default), `openai`, `finetuned`, or `demo` |
| `LLM_MODEL` | Primary Gemini model (default `gemini-3.8-flash`) |
| `LLM_FALLBACK_MODEL` | Optional secondary model used only when the primary id is invalid/unavailable (default `gemini-3.5-flash-lite`) |
| `GEMINI_API_KEY` / `LLM_API_KEY` | Gemini credential (either name works) |
| `DEMO_MODE` | Force deterministic demo providers when `true` |
| `DATABASE_URL` | SQLAlchemy async URL (SQLite by default) |
| `LANGGRAPH_CHECKPOINT_DB` | Optional checkpoint DB path (defaults beside `DATABASE_URL`) |
| `CORS_ORIGINS` | JSON list or comma-separated list of allowed frontend origins |
| `UPLOAD_MAX_BYTES` | Script upload size limit (default 25 MB) |
| `RUN_GEMINI_LIVE_TEST` | Opt in to the live Gemini smoke test (`true`/`false`) |

**Security:** never commit `backend/.env`. The repository ignores `.env`, SQLite
databases, archives, and PDFs. Rotate any key that has ever been shared or exposed.
Keys are only ever read server-side; the browser never receives them.

Only an explicit `DEMO_MODE=true` returns deterministic demo output. In live mode a
missing key, invalid model, auth failure, or quota error is surfaced instead of being
silently replaced with sample content. A configured fallback model is tried only when
the primary model id is rejected as invalid/unavailable; auth, quota, and timeout errors
are never retried against another model. Responses expose `model_used`, `provider`,
`used_fallback`, and `demo_mode` so the UI can show the truth.

To verify Gemini connectivity with exactly one live request (never run by the test suite
unless opted in):

```bash
cd backend
python scripts/test_gemini_connection.py --live
```

The diagnostic prints the configured provider/models, key presence, status, and a
sanitized error. It never prints the key.

---

## Architecture

```text
frontend/ (Next.js App Router, React 19, Tailwind v4)
  app/page.tsx                      DB-backed portfolio dashboard
  app/projects/[id]/page.tsx        project workspace (breakdown, budget, pack)
  components/project/               Overview, Scenes, Budget, Export tabs
  app/assistant/page.tsx            persistent chat UI (streaming, history, confirmation)
  lib/api.ts                        typed API/SSE client
  types/index.ts                    retained-feature TypeScript types

backend/ (FastAPI, SQLAlchemy async, Pydantic v2)
  app/api/v1/dashboard.py           global dashboard aggregation
  app/api/v1/breakdown.py           run/list/edit/delete scenes
  app/api/v1/budget.py              deterministic budget, custom items, suggestions, JSON export
  app/api/v1/pack.py                readiness, LangGraph run, PDF/JSON export
  app/api/v1/assistant.py           REST + SSE assistant endpoints
  app/services/llm_analyzer.py      strict structured breakdown + explicit demo fallback
  app/services/budget_service.py    INR rate model and reconciliation
  app/services/production_graph.py  three-step pack workflow with checkpoints
  app/services/pack_service.py      persisted-data readiness and assembly
```

### Screen Breakdown

`POST /api/projects/{id}/breakdown` sends the saved screenplay to Gemini through
LangChain structured output validated against Pydantic schemas. In **live mode**, LLM or
schema failures raise a real `BreakdownError` and the API returns an error — there is no
silent deterministic fallback. In **demo mode**, scenes are derived explicitly from the
submitted screenplay and labelled as demo output. Scenes can be edited and deleted; every
change is persisted.

### Budget Estimator

The budget is deterministic arithmetic in INR (₹). Regional rates, shooting days, crew,
locations, and contingency produce line items and totals. Confirmed custom expenses are
added with `quantity × unit rate`, then contingency is recomputed. AI suggestions are
advisory only and never alter confirmed totals. The budget and its JSON export are saved.

### Final Production Pack

The LangGraph workflow has three steps:

```text
validate saved artifacts -> assemble pack data -> mark READY
```

Readiness requires a saved screenplay, persisted scenes, a budget with line items, and
reconciled arithmetic. The pack is assembled only from saved data — nothing is fabricated.
Exports are available as PDF (`/api/projects/{id}/export/pdf`) and JSON
(`/api/projects/{id}/export/json`).

### Assistant

Conversations and messages persist in SQLite. The UI streams assistant output over SSE,
supports conversation history, rename, copy, regenerate, stop, and per-project grounding.
The assistant is **read-only**: it cannot run SQL, shell commands, or arbitrary tools.
Asking it to build a production pack returns a confirmation prompt, and the job is only
enqueued after the user explicitly confirms.

---

## Main API Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service, provider, model, demo status |
| `GET` | `/api/dashboard` | Global portfolio dashboard |
| `GET/POST` | `/api/projects` | List/create projects |
| `GET/PATCH/DELETE` | `/api/projects/{id}` | Read/update/delete a project |
| `GET` | `/api/projects/{id}/dashboard` | Per-project summary |
| `POST` | `/api/projects/{id}/breakdown` | Run structured screen breakdown |
| `GET/PUT/DELETE` | `/api/projects/{id}/scenes...` | List/edit/delete persisted scenes |
| `GET/POST` | `/api/projects/{id}/budget` | Read or calculate budget |
| `POST` | `/api/projects/{id}/budget/items` | Add a confirmed expense |
| `DELETE` | `/api/projects/{id}/budget/items/{item_id}` | Remove a confirmed expense |
| `POST` | `/api/projects/{id}/budget/suggestions` | Advisory AI suggestions |
| `GET` | `/api/projects/{id}/budget/export/json` | Export the budget as JSON |
| `GET` | `/api/projects/{id}/production-pack/readiness` | Readiness checklist |
| `POST` | `/api/projects/{id}/production-pack` | Enqueue the three-step pack job |
| `GET` | `/api/jobs/{job_id}` | Job progress/status/result |
| `GET` | `/api/projects/{id}/export/pdf` | Download the pack PDF |
| `GET` | `/api/projects/{id}/export/json` | Download the pack JSON |
| `GET/POST` | `/api/assistant/conversations` | List/create conversations |
| `GET/PATCH/DELETE` | `/api/assistant/conversations/{id}` | Read/rename/delete |
| `POST` | `/api/assistant/conversations/{id}/messages` | Non-streaming reply |
| `POST` | `/api/assistant/conversations/{id}/messages/stream` | SSE streaming reply |
| `POST` | `/api/assistant/conversations/{id}/regenerate` | Regenerate last answer |
| `POST` | `/api/assistant/actions/production-pack` | Confirmation-gated pack run |

Routes for removed features (continuity, evaluation, translations, storyboard, camera
planning, RAG search) are not mounted and return `404`. Their database tables and models
remain intact; no production data is dropped.

---

## Testing

Backend tests use a throwaway SQLite database, demo mode, and mocked providers. They never
consume Gemini quota.

```bash
cd backend
python -m pytest -q
```

Live Gemini smoke test (opt-in, uses real quota):

```bash
# PowerShell
$env:RUN_GEMINI_LIVE_TEST="true"
$env:GEMINI_API_KEY="your-key"
python -m pytest -q tests/test_ai_provider.py
```

Frontend verification:

```bash
cd frontend
npx tsc --noEmit
npm run build
```

---

## Reliability and Honest Reporting

- No mutable screenplay cache; providers are stateless per request.
- No blocking `time.sleep` in async paths.
- One LLM call per step (no accidental duplicate calls).
- Invalid model names and provider errors surface as errors instead of silent success.
- Demo fallback is clearly labelled in API metadata and assistant messages.
- Job polling failures stop with an explicit error; the UI never fakes completion.
- Budget totals are arithmetic, not model guesses.
- Readiness requires persisted artifacts; failed jobs never mark a project ready.

---

## Limitations

- SQLite + `AsyncSqliteSaver` are appropriate for local/single-node use, not distributed
  workers. Move to a shared checkpointer and queue for multi-instance deployments.
- The app has no multi-user auth/RBAC; it is a local production tool.
- The assistant is advisory and read-only. It cannot edit project data directly.
- Gemini model availability and quotas depend on your Google account/project.
- Render Free is ephemeral: SQLite data, checkpoints, and uploads reset on restart.
- Removed feature tables still exist in the database for backward compatibility but are
  not exposed by any API or UI.

---

## Project Layout

```text
ai-film-production-manager/
├── backend/
│   ├── app/
│   │   ├── api/v1/            FastAPI routers (dashboard, projects, scripts, breakdown,
│   │   │                      budget, pack, assistant)
│   │   ├── core/              settings
│   │   ├── models/            SQLAlchemy models (retained for all legacy tables)
│   │   ├── schemas/           Pydantic schemas
│   │   └── services/          AI providers, assistant, breakdown, budget, pack, graph
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/               App Router pages (/, /projects, /assistant, /settings)
│       ├── components/        layout, project tabs, assistant
│       ├── lib/api.ts         API + SSE client
│       └── types/             shared TypeScript types
├── .gsd/                      spec, plan, state
├── render.yaml                Render Blueprint for the backend
├── DEPLOY.md                  Vercel + Render deployment runbook
├── frontend/vercel.json       Vercel build configuration
└── README.md
```
