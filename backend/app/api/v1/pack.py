import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import AsyncSessionLocal, get_db
from app.models import GenerationJob, Project
from app.schemas import (
    JobStatusResponse,
    PackReadinessResponse,
    PackStepStatus,
)
from app.services.ai.factory import get_llm_provider
from app.services.export_service import ExportService
from app.services.pack_service import PackNotReadyError, assemble_pack_data, compute_readiness
from app.services.production_graph import run_production_graph

router = APIRouter()
logger = logging.getLogger(__name__)


async def run_pack_task(project_id: str, job_id: str) -> None:
    try:
        await run_production_graph(project_id=project_id, job_id=job_id)
    except Exception:
        logger.exception("Final Production Pack background task failed for job %s", job_id)
        async with AsyncSessionLocal() as db:
            job = (
                await db.execute(select(GenerationJob).where(GenerationJob.id == job_id))
            ).scalar_one_or_none()
            if job and job.status != "completed":
                job.status = "failed"
                job.message = "Production pack failed"
                await db.commit()


async def _require_project(db: AsyncSession, project_id: str) -> Project:
    project = (
        await db.execute(select(Project).where(Project.id == project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/{project_id}/production-pack/readiness", response_model=PackReadinessResponse)
async def get_pack_readiness(project_id: str, db: AsyncSession = Depends(get_db)):
    await _require_project(db, project_id)
    readiness = await compute_readiness(db, project_id)
    try:
        llm = get_llm_provider()
        model_used = llm.model_name
        demo_mode = settings.DEMO_MODE or llm.provider_name == "demo"
    except Exception:
        model_used = settings.LLM_MODEL or "unconfigured"
        demo_mode = settings.DEMO_MODE
    return PackReadinessResponse(
        project_id=project_id,
        ready=readiness["ready"],
        steps=[PackStepStatus(**step) for step in readiness["steps"]],
        missing=readiness["missing"],
        model_used=model_used,
        demo_mode=demo_mode,
    )


@router.post("/{project_id}/production-pack", response_model=JobStatusResponse)
async def start_production_pack(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    await _require_project(db, project_id)
    readiness = await compute_readiness(db, project_id)
    if not readiness["ready"]:
        raise HTTPException(
            status_code=400,
            detail="Production pack is not ready. Missing: " + ", ".join(readiness["missing"]),
        )

    job = GenerationJob(
        project_id=project_id,
        job_type="final_production_pack",
        status="processing",
        current_step=1,
        total_steps=3,
        progress_percentage=5,
        message="Step 1/3 - Validating saved production data and arithmetic",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    background_tasks.add_task(run_pack_task, project_id, job.id)

    return JobStatusResponse(
        job_id=job.id,
        project_id=project_id,
        job_type=job.job_type,
        status=job.status,
        current_step=job.current_step,
        total_steps=job.total_steps,
        progress_percentage=job.progress_percentage,
        message=job.message,
    )


async def _ready_pack_data(db: AsyncSession, project_id: str):
    try:
        readiness = await compute_readiness(db, project_id)
    except PackNotReadyError as err:
        raise HTTPException(status_code=404, detail=str(err))
    if not readiness["ready"]:
        raise HTTPException(
            status_code=409,
            detail="Production pack is not ready. Missing: " + ", ".join(readiness["missing"]),
        )
    return await assemble_pack_data(db, project_id)


@router.get("/{project_id}/export/pdf")
async def export_pdf(project_id: str, db: AsyncSession = Depends(get_db)):
    data = await _ready_pack_data(db, project_id)
    pdf_bytes = ExportService.generate_pdf(data)
    filename = f"{data['title'].replace(' ', '_')}_Production_Pack.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/{project_id}/export/json")
async def export_json(project_id: str, db: AsyncSession = Depends(get_db)):
    data = await _ready_pack_data(db, project_id)
    json_bytes = ExportService.generate_json(data)
    filename = f"{data['title'].replace(' ', '_')}_Production_Pack.json"
    return Response(
        content=json_bytes,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
