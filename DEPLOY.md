# Deploying FilmGPT

This project deploys as two services:

- **Backend:** FastAPI + SQLite + LangGraph checkpoints on **Render** (free tier)
- **Frontend:** Next.js on **Vercel**

The repository already contains `render.yaml` and `frontend/vercel.json`.
Never put real secrets in Git; set them in the Render/Vercel dashboards.

> **Free-tier warning:** Render's free web service has an ephemeral filesystem.
> The SQLite database, LangGraph checkpoints, and uploaded/exported files reset
> on restart or redeploy. This is fine for a demo. For persistent data, use the
> paid Render disk upgrade described at the end of this guide.

---

## 1. Push the latest code

```bash
git status
git push origin main
```

The GitHub repository is:
`https://github.com/ommahulkar06/ai-film-production-manager`

---

## 2. Deploy the backend on Render (free)

1. Sign in at <https://dashboard.render.com>.
2. Click **New → Blueprint**.
3. Connect the GitHub repository above and apply the root `render.yaml`.
4. When prompted, fill in:
   - `GEMINI_API_KEY` — your Gemini API key.
   - `CORS_ORIGINS` — temporarily `["https://example.com"]`; update it after
     Vercel gives you the real frontend URL.
5. Apply the Blueprint.

Render creates a free web service `filmgpt-api` from `backend/`.

`render.yaml` sets:

```text
ENVIRONMENT=production
DEMO_MODE=false
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.8-flash
LLM_FALLBACK_MODEL=gemini-3.5-flash-lite
DATABASE_URL=sqlite+aiosqlite:///./film_production.db
LANGGRAPH_CHECKPOINT_DB=./film_production.checkpoints.db
STORAGE_PATH=./storage
UPLOAD_MAX_BYTES=26214400
```

The free filesystem is writable but ephemeral. The first startup creates the
database tables and seeds demo data automatically.

### Manual setup instead of Blueprint

| Setting | Value |
| --- | --- |
| Environment | Python |
| Root Directory | `backend` |
| Build Command | `pip install --upgrade pip && pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |
| Instance Type | Free |

Environment variables:

```text
ENVIRONMENT=production
DEMO_MODE=false
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.8-flash
LLM_FALLBACK_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=<set in dashboard only>
DATABASE_URL=sqlite+aiosqlite:///./film_production.db
LANGGRAPH_CHECKPOINT_DB=./film_production.checkpoints.db
STORAGE_PATH=./storage
CORS_ORIGINS=["https://YOUR-VERCEL-APP.vercel.app"]
UPLOAD_MAX_BYTES=26214400
```

After the first deploy, verify:

```text
https://YOUR-RENDER-SERVICE.onrender.com/api/health
```

It should return `"status": "healthy"`, the configured provider/model, and
`"demo_mode": false`.

> Free Render services sleep after inactivity. The first request after sleep
> can take 30–60 seconds. Long production jobs may also be interrupted if the
> service restarts while a background task is running.

---

## 3. Deploy the frontend on Vercel

1. Sign in at <https://vercel.com>.
2. **Add New → Project** and import the same GitHub repository.
3. Set **Root Directory** to `frontend`.
4. Framework preset: **Next.js**.
5. Add the environment variable:

```text
NEXT_PUBLIC_API_URL=https://ai-film-production-manager.onrender.com/api
```

6. Click **Deploy**.

Vercel builds with `next build` and serves `/assistant` as part of the app.

> `NEXT_PUBLIC_API_URL` is embedded at build time. If you change it, redeploy
> the Vercel project.

---

## 4. Lock down CORS

Copy the production Vercel URL, then update Render. The current production value is:

```text
CORS_ORIGINS=["https://frontend-plum-eta-74.vercel.app"]
```

Use a JSON array. Add preview/custom domains as extra entries only if needed:

```text
CORS_ORIGINS=["https://film-gpt.vercel.app","https://film-gpt-git-main.vercel.app"]
```

Redeploy the Render service. A wrong `CORS_ORIGINS` value is the most common
cause of browser-side API failures.

---

## 5. Smoke test the deployed app

1. Open `https://frontend-plum-eta-74.vercel.app`.
2. Check `https://ai-film-production-manager.onrender.com/api/health` and confirm
   `demo_mode: false`, `llm_model: gemini-3.8-flash`, and the expected fallback model.
3. From `backend/`, run one live diagnostic (loads the key from the environment and
   never prints it):

   ```bash
   python scripts/test_gemini_connection.py --live
   ```

4. Open `/assistant` and send a short question. Confirm a real answer or a specific,
   sanitized provider error — never silent demo text.
5. Create/select a project with a script.
6. Run Screen Breakdown and confirm scenes are persisted; an empty model response must
   leave the previous breakdown intact.
7. Calculate the budget, add and delete a custom expense, and confirm totals recalculate.
8. Open Final Production Pack, confirm every missing prerequisite is named with a link
   to Breakdown or Budget, then run the pack.
9. Verify **Job progress** reaches completion and the project page updates.
10. Refresh the assistant and confirm conversation history persists.
11. Restart the Render service and note that free-tier data is reset.

---

## Environment reference

### Backend (Render)

| Variable | Required | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Yes for live AI | Gemini credential; never commit it |
| `LLM_PROVIDER` | Yes | `gemini` |
| `LLM_MODEL` | Yes | Primary model, default `gemini-3.8-flash` |
| `LLM_FALLBACK_MODEL` | No | Used only when the primary model id is invalid/unavailable; default `gemini-3.5-flash-lite` |
| `DEMO_MODE` | Yes | `false` for live AI |
| `DATABASE_URL` | Yes | SQLite path (`./film_production.db` on free tier) |
| `LANGGRAPH_CHECKPOINT_DB` | Yes | Checkpoint path (`./film_production.checkpoints.db`) |
| `STORAGE_PATH` | Yes | Uploads/exports (`./storage`) |
| `CORS_ORIGINS` | Yes | JSON list of allowed frontend origins |
| `UPLOAD_MAX_BYTES` | No | Script upload limit |
| `RUN_GEMINI_LIVE_TEST` | No | Leave `false` in production |

### Frontend (Vercel)

| Variable | Required | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | Public backend base URL ending in `/api` |

---

## Optional paid upgrade: persistent storage

Persistent SQLite requires a paid Render instance type plus a disk.

1. Change `plan: free` to `plan: starter` in `render.yaml`.
2. Point the paths at the mounted disk:

```text
DATABASE_URL=sqlite+aiosqlite:////var/data/film_production.db
LANGGRAPH_CHECKPOINT_DB=/var/data/film_production.checkpoints.db
STORAGE_PATH=/var/data/storage
```

3. Add the disk block:

```yaml
    disk:
      name: filmgpt-data
      mountPath: /var/data
      sizeGB: 1
```

4. Redeploy. Data now survives restarts and redeploys.

---

## Troubleshooting

**Browser shows CORS errors**
- Check `CORS_ORIGINS` is valid JSON and exactly matches the browser origin
  (scheme + host, no trailing slash).
- Redeploy Render after changing it.

**Health check is healthy but the assistant falls back to demo**
- `DEMO_MODE` is still `true`, or `GEMINI_API_KEY` is missing/invalid.
- Check Render logs for sanitized provider errors.

**Production job stalls**
- Free Render services sleep and in-process background tasks stop with the
  process. Use a paid always-on instance for reliable jobs.
- Large Gemini quota errors are intentionally not retried in a loop; check the
  job error message.

**Data disappears after redeploy**
- Expected on the free tier (ephemeral filesystem). Use the paid disk upgrade
  for persistence.

**Next.js build fails on Vercel**
- Confirm **Root Directory** is `frontend`.
- Confirm the Node version is 20+ (Vercel default is fine).

---

## Production limitations

- Free-tier data is ephemeral.
- SQLite + `AsyncSqliteSaver` is single-instance/local. Do not scale the Render
  service to multiple instances against the same SQLite file.
- Background production jobs run inside the web process. For reliable long jobs,
  add a queue/worker (Celery/RQ/Arq) and a managed Postgres database.
- The app has no multi-user authentication/RBAC. Do not expose it publicly with
  sensitive project data until auth is added.
- Storyboard image generation uses the configured image provider (mock by
  default).
