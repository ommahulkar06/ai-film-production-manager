"""Portfolio dashboard backed entirely by persisted records."""

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.models import Budget, GenerationJob, Project, Scene
from app.schemas import (
    GlobalDashboardResponse,
    RecentActivity,
    RecentProjectSummary,
)
from app.services.ai.factory import get_llm_provider

router = APIRouter()


@router.get("", response_model=GlobalDashboardResponse)
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    total_projects = (await db.execute(select(func.count(Project.id)))).scalar() or 0
    total_scenes = (await db.execute(select(func.count(Scene.id)))).scalar() or 0
    ready_projects = (
        await db.execute(select(func.count(Project.id)).where(Project.status == "ready"))
    ).scalar() or 0
    draft_projects = total_projects - ready_projects

    projects = (
        await db.execute(select(Project).order_by(desc(Project.updated_at)).limit(8))
    ).scalars().all()

    recent_projects = []
    total_budget = 0.0
    for project in projects:
        scene_count = (
            await db.execute(select(func.count(Scene.id)).where(Scene.project_id == project.id))
        ).scalar() or 0
        budget = (
            await db.execute(
                select(Budget)
                .where(Budget.project_id == project.id)
                .order_by(desc(Budget.created_at))
            )
        ).scalars().first()
        if budget:
            total_budget += budget.total_budget or 0.0
        recent_projects.append(
            RecentProjectSummary(
                id=project.id,
                title=project.title,
                genre=project.genre,
                status=project.status,
                production_readiness=project.production_readiness,
                scene_count=scene_count,
                budget_total=budget.total_budget if budget else 0.0,
                currency_symbol=budget.currency_symbol if budget else "₹",
                updated_at=project.updated_at,
            )
        )

    jobs = (
        await db.execute(select(GenerationJob).order_by(desc(GenerationJob.updated_at)).limit(8))
    ).scalars().all()
    project_titles = {
        row[0]: row[1]
        for row in (
            await db.execute(select(Project.id, Project.title))
        ).all()
    }
    recent_activities = [
        RecentActivity(
            job_id=job.id,
            project_id=job.project_id,
            project_title=project_titles.get(job.project_id, "Unknown project"),
            job_type=job.job_type,
            status=job.status,
            message=job.message,
            updated_at=job.updated_at,
        )
        for job in jobs
    ]

    try:
        llm = get_llm_provider()
        model_used = llm.model_name
        demo_mode = settings.DEMO_MODE or llm.provider_name == "demo"
    except Exception:
        model_used = settings.LLM_MODEL or "unconfigured"
        demo_mode = settings.DEMO_MODE

    return GlobalDashboardResponse(
        total_projects=total_projects,
        total_scenes=total_scenes,
        total_budget=round(total_budget, 2),
        currency_symbol="₹",
        ready_projects=ready_projects,
        draft_projects=draft_projects,
        recent_projects=recent_projects,
        recent_activities=recent_activities,
        model_used=model_used,
        demo_mode=demo_mode,
    )
