from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db
from app.models import Project, StoryboardFrame, Shot
from app.schemas import StoryboardFrameSchema
from app.services.storyboard_generator import StoryboardGenerator

router = APIRouter()


@router.get("/{project_id}/storyboard", response_model=List[StoryboardFrameSchema])
async def get_storyboard_frames(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(StoryboardFrame).where(StoryboardFrame.project_id == project_id).order_by(StoryboardFrame.shot_number)
    frames = (await db.execute(stmt)).scalars().all()
    return frames


@router.post("/{project_id}/storyboard/regenerate/{frame_id}", response_model=StoryboardFrameSchema)
async def regenerate_storyboard_frame(
    project_id: str,
    frame_id: str,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(StoryboardFrame).where(
        StoryboardFrame.id == frame_id,
        StoryboardFrame.project_id == project_id
    )
    frame = (await db.execute(stmt)).scalar_one_or_none()
    if not frame:
        raise HTTPException(status_code=404, detail="Storyboard frame not found")

    generator = StoryboardGenerator()
    # Create shot schema mock from frame attributes
    from app.schemas import ShotSchema
    shot_mock = ShotSchema(
        id=frame.shot_id,
        shot_number=frame.shot_number,
        shot_type="Wide",
        framing="Cinematic",
        camera_angle=frame.angle,
        camera_movement="Static",
        lens="50mm T1.5",
        composition="Rule of thirds",
        lighting=frame.lighting,
        depth_of_field="Shallow",
        subject=frame.visual_description,
        purpose="Visual keyframe",
        reason="Visual director storyboard reference"
    )

    new_data = await generator.generate_frame(
        scene_id=frame.scene_id,
        shot=shot_mock
    )

    frame.image_url = new_data["image_url"]
    frame.generation_status = "completed"
    await db.commit()
    await db.refresh(frame)
    return frame


@router.delete("/{project_id}/storyboard/{frame_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_storyboard_frame(
    project_id: str,
    frame_id: str,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(StoryboardFrame).where(
        StoryboardFrame.id == frame_id,
        StoryboardFrame.project_id == project_id
    )
    frame = (await db.execute(stmt)).scalar_one_or_none()
    if not frame:
        raise HTTPException(status_code=404, detail="Frame not found")
    await db.delete(frame)
    await db.commit()
    return None
