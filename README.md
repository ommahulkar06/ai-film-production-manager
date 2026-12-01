# FilmGPT — AI Film Production Manager

FilmGPT turns a rough script into a structured, production-ready package. It keeps the
original film-production workspace (projects, scripts, scenes, shots, schedule, budget,
storyboards, translations, continuity, evaluation, and export) and adds:

- **LangChain + Gemini** through the existing provider/config abstraction.
- **LangGraph orchestration** for the full production pipeline with persisted job progress.
- A persistent **ChatGPT-style assistant** at `/assistant`.

Demo mode is fully deterministic. When no valid Gemini key is configured, the app still
works, but every AI result is labeled as a demo fallback — it is never reported as a live
model success.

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

The included blueprint uses Render's **free** tier, so SQLite data and uploaded
files reset when the service restarts or redeploys. For persistent data, upgrade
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
| `LLM_MODEL` | Gemini model name, e.g. `gemini-2.5-flash` |
| `GEMINI_API_KEY` / `LLM_API_KEY` | Gemini credential (either name works) |
| `DEMO_MODE` | Force deterministic demo providers when `true` |
| `DATABASE_URL` | SQLAlchemy async URL (SQLite by default) |
| `LANGGRAPH_CHECKPOINT_DB` | Optional checkpoint DB path (defaults beside `DATABASE_URL`) |
| `CORS_ORIGINS` | JSON list of allowed frontend origins |
| `UPLOAD_MAX_BYTES` | Script upload size limit (default 25 MB) |
| `RUN_GEMINI_LIVE_TEST` | Opt in to the live Gemini smoke test (`true`/`false`) |

**Security:** never commit `backend/.env`. The repository ignores `.env`, SQLite
databases, archives, and PDFs. Rotate any key that has ever been shared or exposed.

If `DEMO_MODE=true`, the provider key is missing, or the LangChain provider cannot be
constructed, the factory falls back to `DemoLLMProvider`. Responses expose
`model_used`, `used_fallback`, and usage metadata so the UI can show the truth.

---

## Architecture

```text
frontend/ (Next.js App Router, React 19, Tailwind v4)
  app/assistant/page.tsx        persistent chat UI (streaming, history, copy, regenerate)
  components/assistant/*        message rendering + confirmation UI
  lib/api.ts                    typed API/SSE client
  components/ui/PipelineModal   honest job polling (no simulated success)

backend/ (FastAPI, SQLAlchemy async, Pydantic v2)
  app/services/ai/              LLMProvider interface + Gemini/Demo/OpenAI/FineTuned
  app/services/assistant_service.py     conversations, context, streaming, confirmation
  app/services/production_graph.py      LangGraph state machine + SQLite checkpoints
  app/services/pipeline_orchestrator.py thin facade over the graph
  app/api/v1/assistant.py       REST + SSE assistant endpoints
  app/api/v1/production.py      production-pack trigger and job status
```

### LangChain provider

`GeminiLLMProvider` uses `langchain_google_genai.ChatGoogleGenerativeAI` with async
invocation, streaming, Pydantic structured output, usage metadata, sanitized errors, and
bounded transient retries (max 2). Quota errors are not retried in a loop. Providers are
created fresh per request, so there is no mutable cross-request screenplay cache.

### LangGraph pipeline

The production package is orchestrated as an explicit graph:

```text
load -> analyze -> enhance -> breakdown -> camera -> schedule -> budget
     -> translate -> storyboard -> continuity -> evaluate -> finalize
```

`FilmProductionState` is serializable; the graph persists checkpoints with
`AsyncSqliteSaver`, updates `GenerationJob` progress per node, routes failures with
limited retries, and writes the final `result_payload`. A project is only marked ready
when the graph actually completes and the computed readiness check passes.

### Assistant

Conversations and messages persist in SQLite. The UI streams assistant output over SSE,
supports conversation history, copy, regenerate, stop, and per-project grounding. The
assistant is **read-only**: it cannot run SQL, shell commands, or arbitrary tools.
Asking it to run a production package returns a confirmation prompt, and the job is only
enqueued after the user explicitly confirms in the UI.

---

## Main API Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service, provider, model, demo status |
| `GET/POST` | `/api/projects` | List/create projects |
| `POST` | `/api/projects/{id}/production-pack` | Enqueue the full pipeline |
| `GET` | `/api/jobs/{job_id}` | Job progress/status/result |
| `GET/POST` | `/api/assistant/conversations` | List/create conversations |
| `GET/PATCH/DELETE` | `/api/assistant/conversations/{id}` | Read/rename/delete |
| `POST` | `/api/assistant/conversations/{id}/messages` | Non-streaming reply |
| `POST` | `/api/assistant/conversations/{id}/messages/stream` | SSE streaming reply |
| `POST` | `/api/assistant/conversations/{id}/regenerate` | Regenerate last answer |
| `POST` | `/api/assistant/actions/production-pack` | Confirmation-gated pipeline run |

Existing project, script, scene, camera, budget, schedule, storyboard, translation,
continuity, evaluation, RAG, and export routes remain under `/api`.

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

`npm run lint` still reports pre-existing warnings/errors in older components. The
assistant, pipeline modal, and new API/types code are lint-clean.

---

## Reliability and Honest Reporting

- No mutable screenplay cache; providers are stateless per request.
- No blocking `time.sleep` in async paths.
- One LLM call per step (no accidental duplicate enhancement calls).
- Invalid model names and provider errors surface as errors instead of silent success.
- Demo fallback is clearly labeled in job metadata and assistant messages.
- Job polling failures stop with an explicit error; the UI never fakes completion.
- Readiness and quality scores are computed heuristics, not model accuracy guarantees.
- Failed or interrupted pipelines do not mark projects ready.

---

## Limitations

- SQLite + `AsyncSqliteSaver` are appropriate for local/single-node use, not distributed
  workers. Move to a shared checkpointer and queue for multi-instance deployments.
- The app has no multi-user auth/RBAC; it is a local production tool.
- The assistant is advisory and read-only. It cannot edit project data directly.
- Gemini model availability and quotas depend on your Google account/project.
- Storyboard images use the configured image provider; the default is a mock provider.

---

## Project Layout

```text
ai-film-production-manager/
├── backend/
│   ├── app/
│   │   ├── api/v1/            FastAPI routers
│   │   ├── core/              settings
│   │   ├── models/            SQLAlchemy models
│   │   ├── schemas/           Pydantic schemas
│   │   └── services/          AI providers, assistant, graph, pipeline, engines
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/               App Router pages (/assistant, /projects, ...)
│       ├── components/        layout, ui, project tabs, assistant
│       ├── lib/api.ts         API + SSE client
│       └── types/             shared TypeScript types
├── .gsd/                      spec, plan, audit, state
├── render.yaml                Render Blueprint for the backend
├── DEPLOY.md                  Vercel + Render deployment runbook
├── frontend/vercel.json       Vercel build configuration
└── README.md
```
