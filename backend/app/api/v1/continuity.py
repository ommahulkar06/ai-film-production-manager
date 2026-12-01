from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.db.session import get_db
from app.models import Project, Scene, ContinuityIssue
from app.schemas import ContinuityIssueSchema
from app.services.continuity_checker import ContinuityChecker

router = APIRouter()


@router.get("/{project_id}/continuity", response_model=List[ContinuityIssueSchema])
async def list_continuity_issues(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(ContinuityIssue).where(ContinuityIssue.project_id == project_id)
    issues = (await db.execute(stmt)).scalars().all()
    return issues


@router.post("/{project_id}/continuity", response_model=List[ContinuityIssueSchema])
async def audit_continuity(project_id: str, db: AsyncSession = Depends(get_db)):
    # Fetch scenes
    scenes_stmt = select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number)
    db_scenes = (await db.execute(scenes_stmt)).scalars().all()

    scenes_data = [
        {
            "scene_id": s.scene_id,
            "heading": s.heading,
            "time": s.time_of_day,
            "characters": s.characters or [],
            "wardrobe": s.wardrobe or [],
            "props": s.props or []
        }
        for s in db_scenes
    ]

    new_issues = ContinuityChecker.inspect(scenes_data)

    await db.execute(delete(ContinuityIssue).where(ContinuityIssue.project_id == project_id))
    for ci in new_issues:
        db.add(ContinuityIssue(
            project_id=project_id,
            scene_from_id=ci.scene_from_id,
            scene_to_id=ci.scene_to_id,
            category=ci.category,
            severity=ci.severity,
            issue_text=ci.issue_text,
            suggestion=ci.suggestion,
            resolved=ci.resolved
        ))

    await db.commit()

    # Re-fetch
    stmt = select(ContinuityIssue).where(ContinuityIssue.project_id == project_id)
    return (await db.execute(stmt)).scalars().all()


@router.put("/{project_id}/continuity/{issue_id}/resolve", response_model=ContinuityIssueSchema)
async def resolve_continuity_issue(
    project_id: str,
    issue_id: str,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(ContinuityIssue).where(
        ContinuityIssue.id == issue_id,
        ContinuityIssue.project_id == project_id
    )
    issue = (await db.execute(stmt)).scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    issue.resolved = True
    await db.commit()
    await db.refresh(issue)
    return issue
