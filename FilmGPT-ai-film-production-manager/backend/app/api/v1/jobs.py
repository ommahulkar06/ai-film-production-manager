from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models import GenerationJob
from app.schemas import JobStatusResponse

router = APIRouter()


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(GenerationJob).where(GenerationJob.id == job_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Generation job not found")

    return JobStatusResponse(
        job_id=job.id,
        project_id=job.project_id,
        job_type=job.job_type,
        status=job.status,
        current_step=job.current_step,
        total_steps=job.total_steps,
        progress_percentage=job.progress_percentage,
        message=job.message,
        error_message=job.error_message,
        result_payload=job.result_payload or {}
    )
