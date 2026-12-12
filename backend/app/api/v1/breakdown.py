from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Project, Scene
from app.schemas import BreakdownResponse, SceneResponse, SceneUpdate
from app.services.breakdown_service import BreakdownService
from app.services.llm_analyzer import BreakdownError

router = APIRouter()


@router.get("/{project_id}/scenes", response_model=List[SceneResponse])
async def list_scenes(project_id: str, db: AsyncSession = Depends(get_db)):
    scenes = (
        await db.execute(
            select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number)
        )
    ).scalars().all()
    return scenes


@router.post("/{project_id}/breakdown", response_model=BreakdownResponse)
async def run_breakdown(project_id: str, db: AsyncSession = Depends(get_db)):
    project = (
        await db.execute(select(Project).where(Project.id == project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        summary, scenes = await BreakdownService().run(db, project)
    except BreakdownError as err:
        await db.rollback()
        raise HTTPException(status_code=err.status_code, detail=str(err))

    return BreakdownResponse(
        project_id=project_id,
        scene_count=summary["scene_count"],
        character_count=summary["character_count"],
        location_count=summary["location_count"],
        model_used=summary["model_used"],
        provider=summary["provider"],
        demo_mode=summary["demo_mode"],
        used_fallback=summary.get("used_fallback", False),
        scenes=[SceneResponse.model_validate(scene) for scene in scenes],
    )


@router.put("/{project_id}/scenes/{scene_db_id}", response_model=SceneResponse)
async def update_scene(
    project_id: str,
    scene_db_id: str,
    data: SceneUpdate,
    db: AsyncSession = Depends(get_db),
):
    scene = (
        await db.execute(
            select(Scene).where(Scene.id == scene_db_id, Scene.project_id == project_id)
        )
    ).scalar_one_or_none()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    update_dict = data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(scene, field, value)

    await db.commit()
    await db.refresh(scene)
    return scene


@router.delete("/{project_id}/scenes/{scene_db_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scene(project_id: str, scene_db_id: str, db: AsyncSession = Depends(get_db)):
    scene = (
        await db.execute(
            select(Scene).where(Scene.id == scene_db_id, Scene.project_id == project_id)
        )
    ).scalar_one_or_none()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    await db.delete(scene)
    await db.commit()
    return None
