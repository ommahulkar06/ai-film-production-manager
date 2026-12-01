from typing import List, Dict, Any, Optional
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db, AsyncSessionLocal
from app.models import (
    Project, Script, Scene, Shot, Character, Location, Budget,
    BudgetItem, Schedule, ScheduleDay, CastMember, CrewMember,
    EquipmentItem, OptimizationRecommendation, GenerationJob
)
from app.schemas import (
    BudgetResponse, ScheduleResponse, CastMemberSchema, CrewMemberSchema,
    EquipmentSchema, OptimizationRecommendationSchema, JobStatusResponse
)
from app.services.pipeline_orchestrator import PipelineOrchestrator

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/{project_id}/scenes")
async def list_scenes(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number)
    scenes = (await db.execute(stmt)).scalars().all()
    return scenes


@router.get("/{project_id}/camera-plan")
async def get_camera_plan(project_id: str, db: AsyncSession = Depends(get_db)):
    scenes_stmt = select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number)
    scenes = (await db.execute(scenes_stmt)).scalars().all()

    result = []
    for sc in scenes:
        shots_stmt = select(Shot).where(Shot.scene_id == sc.id).order_by(Shot.shot_number)
        shots = (await db.execute(shots_stmt)).scalars().all()
        result.append({
            "scene_id": sc.scene_id,
            "scene_number": sc.scene_number,
            "heading": sc.heading,
            "location": sc.location_name,
            "time": sc.time_of_day,
            "shots": shots
        })
    return result


@router.get("/{project_id}/budget", response_model=BudgetResponse)
async def get_project_budget(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Budget).where(Budget.project_id == project_id).order_by(desc(Budget.created_at))
    budget = (await db.execute(stmt)).scalars().first()
    if not budget:
        raise HTTPException(status_code=404, detail="No budget calculated for project yet")

    # Fetch budget items
    items_stmt = select(BudgetItem).where(BudgetItem.budget_id == budget.id)
    items = (await db.execute(items_stmt)).scalars().all()

    return BudgetResponse(
        id=budget.id,
        project_id=budget.project_id,
        currency=budget.currency,
        currency_symbol=budget.currency_symbol,
        subtotal=budget.subtotal,
        contingency_percentage=budget.contingency_percentage,
        contingency_amount=budget.contingency_amount,
        total_budget=budget.total_budget,
        low_budget=budget.low_budget,
        high_budget=budget.high_budget,
        assumptions=budget.assumptions or [],
        items=items
    )


@router.get("/{project_id}/schedule", response_model=ScheduleResponse)
async def get_project_schedule(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Schedule).where(Schedule.project_id == project_id).order_by(desc(Schedule.created_at))
    schedule = (await db.execute(stmt)).scalars().first()
    if not schedule:
        raise HTTPException(status_code=404, detail="No schedule found for project")

    days_stmt = select(ScheduleDay).where(ScheduleDay.schedule_id == schedule.id).order_by(ScheduleDay.day_number)
    days = (await db.execute(days_stmt)).scalars().all()

    return ScheduleResponse(
        id=schedule.id,
        project_id=schedule.project_id,
        total_shooting_days=schedule.total_shooting_days,
        optimization_notes=schedule.optimization_notes or "",
        days=days
    )


@router.get("/{project_id}/cast-crew")
async def get_cast_and_crew(project_id: str, db: AsyncSession = Depends(get_db)):
    cast_stmt = select(CastMember).where(CastMember.project_id == project_id)
    cast = (await db.execute(cast_stmt)).scalars().all()

    crew_stmt = select(CrewMember).where(CrewMember.project_id == project_id)
    crew = (await db.execute(crew_stmt)).scalars().all()

    return {"cast": cast, "crew": crew}


@router.get("/{project_id}/equipment")
async def get_equipment_list(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(EquipmentItem).where(EquipmentItem.project_id == project_id)
    equipment = (await db.execute(stmt)).scalars().all()
    return equipment


@router.get("/{project_id}/optimize", response_model=List[OptimizationRecommendationSchema])
async def get_optimizations(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(OptimizationRecommendation).where(OptimizationRecommendation.project_id == project_id)
    recs = (await db.execute(stmt)).scalars().all()
    return recs


async def run_pipeline_task(project_id: str, job_id: str):
    async with AsyncSessionLocal() as session:
        try:
            orchestrator = PipelineOrchestrator(session)
            await orchestrator.run_full_pipeline(project_id=project_id, job_id=job_id)
        except Exception as e:
            logger.exception("Background production pipeline failed for job %s", job_id)
            stmt = select(GenerationJob).where(GenerationJob.id == job_id)
            res = await session.execute(stmt)
            job = res.scalar_one_or_none()
            if job:
                job.status = "failed"
                job.error_message = str(e)[:4000]
                job.message = "Pipeline failed"
                await session.commit()


@router.post("/{project_id}/production-pack", response_model=JobStatusResponse)
async def trigger_full_production_pack(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    1-Click Master Pipeline:
    Launches complete 10-step production package generation asynchronously.
    """
    stmt = select(Project).where(Project.id == project_id)
    project = (await db.execute(stmt)).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    script_stmt = (
        select(Script)
        .where(Script.project_id == project_id)
        .order_by(Script.created_at.desc())
    )
    script = (await db.execute(script_stmt)).scalars().first()
    if not script:
        raise HTTPException(
            status_code=400,
            detail="Add a script before generating a production pack.",
        )

    job = GenerationJob(
        project_id=project_id,
        job_type="full_production_package",
        status="processing",
        current_step=1,
        total_steps=10,
        progress_percentage=5,
        message="Step 1/10 - Initializing production pipeline"
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Queue background execution
    background_tasks.add_task(run_pipeline_task, project_id, job.id)

    return JobStatusResponse(
        job_id=job.id,
        project_id=project_id,
        job_type=job.job_type,
        status=job.status,
        current_step=job.current_step,
        total_steps=job.total_steps,
        progress_percentage=job.progress_percentage,
        message=job.message
    )
