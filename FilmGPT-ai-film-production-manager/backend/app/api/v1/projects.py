from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.db.session import get_db
from app.models import (
    Project, Script, Scene, Character, Location, Budget,
    Schedule, ContinuityIssue, GenerationJob
)
from app.schemas import (
    ProjectCreate, ProjectUpdate, ProjectResponse, DashboardSummaryResponse
)
from app.core.config import settings
from app.services.ai.factory import get_llm_provider

router = APIRouter()


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(data: ProjectCreate, db: AsyncSession = Depends(get_db)):
    project = Project(
        title=data.title,
        genre=data.genre,
        primary_language=data.primary_language,
        additional_languages=data.additional_languages,
        target_duration=data.target_duration,
        estimated_runtime=data.estimated_runtime,
        production_type=data.production_type,
        budget_range=data.budget_range,
        country_region=data.country_region,
        production_scale=data.production_scale,
        target_audience=data.target_audience,
        status="draft"
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("", response_model=List[ProjectResponse])
async def list_projects(db: AsyncSession = Depends(get_db)):
    stmt = select(Project).order_by(desc(Project.created_at))
    res = await db.execute(stmt)
    return res.scalars().all()


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Project).where(Project.id == project_id)
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, data: ProjectUpdate, db: AsyncSession = Depends(get_db)):
    stmt = select(Project).where(Project.id == project_id)
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    update_dict = data.model_dump(exclude_unset=True)
    for field, val in update_dict.items():
        setattr(project, field, val)

    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Project).where(Project.id == project_id)
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    await db.delete(project)
    await db.commit()
    return None


@router.get("/{project_id}/dashboard", response_model=DashboardSummaryResponse)
async def get_project_dashboard(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Project).where(Project.id == project_id)
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Counts
    scene_cnt = (await db.execute(select(func.count(Scene.id)).where(Scene.project_id == project_id))).scalar() or 0
    char_cnt = (await db.execute(select(func.count(Character.id)).where(Character.project_id == project_id))).scalar() or 0
    loc_cnt = (await db.execute(select(func.count(Location.id)).where(Location.project_id == project_id))).scalar() or 0
    warn_cnt = (await db.execute(select(func.count(ContinuityIssue.id)).where(ContinuityIssue.project_id == project_id))).scalar() or 0

    # Budget
    b_res = await db.execute(select(Budget).where(Budget.project_id == project_id).order_by(desc(Budget.created_at)))
    budget_obj = b_res.scalars().first()
    est_budget = budget_obj.total_budget if budget_obj else 0.0

    # Shooting days
    s_res = await db.execute(select(Schedule).where(Schedule.project_id == project_id).order_by(desc(Schedule.created_at)))
    sched_obj = s_res.scalars().first()
    shooting_days = sched_obj.total_shooting_days if sched_obj else max(1, round(scene_cnt / 3))

    llm = get_llm_provider()

    return DashboardSummaryResponse(
        project_id=project.id,
        title=project.title,
        genre=project.genre,
        scene_count=scene_cnt,
        character_count=char_cnt,
        location_count=loc_cnt,
        shooting_days=shooting_days,
        estimated_budget=est_budget,
        currency_symbol="₹",
        production_readiness=project.production_readiness,
        ai_quality_score=project.ai_quality_score,
        continuity_warning_count=warn_cnt,
        recent_generations=[
            {"step": "Screenplay Enhancement", "status": "Ready", "updated": "Just now"},
            {"step": "Camera & Shot Breakdown", "status": "Ready", "updated": "Just now"},
            {"step": "Deterministic Budget Plan", "status": "Ready", "updated": "Just now"},
            {"step": "Multilingual Scripts", "status": "Ready", "updated": "Just now"}
        ],
        model_used=llm.model_name,
        is_demo_mode=settings.DEMO_MODE
    )
