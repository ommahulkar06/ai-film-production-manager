# Deploying FilmGPT

This project deploys as two services:

- **Backend:** FastAPI + SQLite + LangGraph checkpoints on **Render**
- **Frontend:** Next.js on **Vercel**

The repository already contains `render.yaml` and `frontend/vercel.json`.
Never put real secrets in Git; set them in the Render/Vercel dashboards.

---

## 1. Push the latest code

```bash
git status
git push origin main
```

The GitHub repository is:
`https://github.com/ommahulkar06/ai-film-production-manager`

---

## 2. Deploy the backend on Render

1. Sign in at <https://dashboard.render.com>.
2. Click **New → Blueprint**.
3. Connect the GitHub repository above and apply the root `render.yaml`.
4. When prompted, fill in:
   - `GEMINI_API_KEY` — your Gemini API key.
   - `CORS_ORIGINS` — temporarily `["https://example.com"]`; update it after
     Vercel gives you the real frontend URL.
5. Apply the Blueprint.

Render creates:

- Web service `filmgpt-api` from `backend/`
- Persistent disk `filmgpt-data` mounted at `/var/data`
- SQLite database `/var/data/film_production.db`
- LangGraph checkpoints `/var/data/film_production.checkpoints.db`
- Uploads/exports under `/var/data/storage`

> **Cost note:** Render persistent disks require a paid instance type. On the
> free tier, use an ephemeral database only for a throwaway demo; data will be
> lost on restart/redeploy.

### Manual setup instead of Blueprint

If you prefer the dashboard:

| Setting | Value |
| --- | --- |
| Environment | Python |
| Root Directory | `backend` |
| Build Command | `pip install --upgrade pip && pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |
| Disk mount | `/var/data`, 1 GB |

Environment variables:

```text
ENVIRONMENT=production
DEMO_MODE=false
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash
GEMINI_API_KEY=<set in dashboard only>
DATABASE_URL=sqlite+aiosqlite:////var/data/film_production.db
LANGGRAPH_CHECKPOINT_DB=/var/data/film_production.checkpoints.db
STORAGE_PATH=/var/data/storage
CORS_ORIGINS=["https://YOUR-VERCEL-APP.vercel.app"]
UPLOAD_MAX_BYTES=26214400
```

After the first deploy, verify:

```text
https://YOUR-RENDER-SERVICE.onrender.com/api/health
```

It should return `"status": "healthy"`, the configured provider/model, and
`"demo_mode": false`.

---

## 3. Deploy the frontend on Vercel

1. Sign in at <https://vercel.com>.
2. **Add New → Project** and import the same GitHub repository.
3. Set **Root Directory** to `frontend`.
4. Framework preset: **Next.js**.
5. Add the environment variable:

```text
NEXT_PUBLIC_API_URL=https://YOUR-RENDER-SERVICE.onrender.com/api
```

6. Click **Deploy**.

Vercel builds with `next build` and serves the `/assistant` route as part of
the app.

> `NEXT_PUBLIC_API_URL` is embedded at build time. If you change it, redeploy
> the Vercel project.

---

## 4. Lock down CORS

Copy the production Vercel URL, then update Render:

```text
CORS_ORIGINS=["https://YOUR-VERCEL-APP.vercel.app"]
```

Use a JSON array. Add preview/custom domains as extra entries only if needed:

```text
CORS_ORIGINS=["https://film-gpt.vercel.app","https://film-gpt-git-main.vercel.app"]
```

Redeploy the Render service. A wrong `CORS_ORIGINS` value is the most common
cause of browser-side API failures.

---

## 5. Smoke test the deployed app

1. Open `https://YOUR-VERCEL-APP.vercel.app`.
2. Open `/assistant` and send a short question.
3. Confirm the reply is real (not labeled “Demo fallback”).
4. Create/select a project with a script.
5. Run the production pack and confirm the cost prompt.
6. Verify **Job progress** reaches completion and the project page updates.
7. Refresh the assistant and confirm conversation history persists.

---

## Environment reference

### Backend (Render)

| Variable | Required | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Yes for live AI | Gemini credential; never commit it |
| `LLM_PROVIDER` | Yes | `gemini` |
| `LLM_MODEL` | Yes | e.g. `gemini-2.5-flash` |
| `DEMO_MODE` | Yes | `false` for live AI |
| `DATABASE_URL` | Yes | SQLite path on the persistent disk |
| `LANGGRAPH_CHECKPOINT_DB` | Yes | Checkpoint path on the persistent disk |
| `STORAGE_PATH` | Yes | Uploads/exports on the persistent disk |
| `CORS_ORIGINS` | Yes | JSON list of allowed frontend origins |
| `UPLOAD_MAX_BYTES` | No | Script upload limit |
| `RUN_GEMINI_LIVE_TEST` | No | Leave `false` in production |

### Frontend (Vercel)

| Variable | Required | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | Public backend base URL ending in `/api` |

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
- Render free services can sleep and in-process background tasks stop with the
  process. Use a paid always-on instance.
- Large Gemini quota errors are intentionally not retried in a loop; check the
  job error message.

**Data disappears after redeploy**
- The SQLite paths are not on the persistent disk, or the service is on a tier
  without disks. Confirm `/var/data` and the disk attachment.

**Next.js build fails on Vercel**
- Confirm **Root Directory** is `frontend`.
- Confirm the Node version is 20+ (Vercel default is fine).

---

## Production limitations

- SQLite + `AsyncSqliteSaver` is single-instance/local. Do not scale the Render
  service to multiple instances against the same SQLite file.
- Background production jobs run inside the web process. For reliable long jobs,
  add a queue/worker (Celery/RQ/Arq) and a managed Postgres database.
- The app has no multi-user authentication/RBAC. Do not expose it publicly with
  sensitive project data until auth is added.
- Storyboard image generation uses the configured image provider (mock by
  default).
