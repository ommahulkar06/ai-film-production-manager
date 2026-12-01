import asyncio
import os
import sys

os.environ.setdefault("DEMO_MODE", "true")
os.environ.setdefault("LLM_PROVIDER", "demo")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("LLM_API_KEY", "")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_pipeline_smoke.db")
os.environ.setdefault("LANGGRAPH_CHECKPOINT_DB", "./_pipeline_smoke.checkpoints.db")

from app.db.session import AsyncSessionLocal, engine, init_db, Base
from app.models import Project, Script, GenerationJob
from app.services.production_graph import run_production_graph


async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await init_db()

    async with AsyncSessionLocal() as db:
        project = Project(title="Smoke Film", genre="Thriller")
        db.add(project)
        await db.flush()
        db.add(Script(project_id=project.id, raw_content="INT. ROOM - NIGHT\n\nRAVI\nWe have to go.\n"))
        job = GenerationJob(project_id=project.id, status="processing")
        db.add(job)
        await db.commit()
        pid, jid = project.id, job.id

    state = await run_production_graph(pid, jid)
    print("STATUS", state.get("status"), "PROGRESS", state.get("progress"))
    print("ERROR", state.get("error"))
    print("READINESS", state.get("readiness"), "QUALITY", state.get("quality_score"))
    print("SCENES", len(state.get("scenes", [])), "SHOTS", len(state.get("shots", [])))
    print("PAYLOAD", state.get("result_payload"))

    async with AsyncSessionLocal() as db:
        job = await db.get(GenerationJob, jid)
        print("JOB", job.status, job.progress_percentage, job.message)
        project = await db.get(Project, pid)
        print("PROJECT", project.status, project.production_readiness, project.ai_quality_score)


asyncio.run(main())
