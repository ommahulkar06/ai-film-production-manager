from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.db.session import get_db
from app.models import Project, Script, Scene, Character, Location, Budget
from app.schemas import (
    ProjectCreate, ProjectUpdate, ProjectResponse, DashboardSummaryResponse
)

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

    # Counts — always read from the database, never from constants.
    scene_cnt = (await db.execute(select(func.count(Scene.id)).where(Scene.project_id == project_id))).scalar() or 0
    char_cnt = (await db.execute(select(func.count(Character.id)).where(Character.project_id == project_id))).scalar() or 0
    loc_cnt = (await db.execute(select(func.count(Location.id)).where(Location.project_id == project_id))).scalar() or 0
    script_cnt = (await db.execute(select(func.count(Script.id)).where(Script.project_id == project_id))).scalar() or 0

    # Budget
    b_res = await db.execute(select(Budget).where(Budget.project_id == project_id).order_by(desc(Budget.created_at)))
    budget_obj = b_res.scalars().first()
    est_budget = budget_obj.total_budget if budget_obj else 0.0

    return DashboardSummaryResponse(
        project_id=project.id,
        title=project.title,
        genre=project.genre,
        status=project.status,
        scene_count=scene_cnt,
        character_count=char_cnt,
        location_count=loc_cnt,
        estimated_budget=est_budget,
        currency_symbol=budget_obj.currency_symbol if budget_obj else "₹",
        production_readiness=project.production_readiness,
        script_present=script_cnt > 0,
        scenes_present=scene_cnt > 0,
        budget_present=budget_obj is not None,
        updated_at=project.updated_at,
    )
