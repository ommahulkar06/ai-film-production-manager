from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, delete

from app.db.session import get_db
from app.models import (
    Project, Scene, Shot, Character, Budget, Script,
    EvaluationRun, ReviewerFeedback, Translation, StoryboardFrame
)
from app.schemas import (
    EvaluationRunResponse, ReviewerFeedbackCreate, ReviewerFeedbackResponse
)
from app.services.evaluation_engine import EvaluationEngine

router = APIRouter()


@router.get("/{project_id}/evaluation", response_model=EvaluationRunResponse)
async def get_evaluation_results(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(EvaluationRun).where(EvaluationRun.project_id == project_id).order_by(desc(EvaluationRun.created_at))
    run = (await db.execute(stmt)).scalars().first()
    if not run:
        raise HTTPException(status_code=404, detail="No evaluation run found for this project")
    return run


@router.post("/{project_id}/evaluation/run", response_model=EvaluationRunResponse)
async def trigger_evaluation_run(project_id: str, db: AsyncSession = Depends(get_db)):
    # Gather project artifacts
    scenes = (await db.execute(select(Scene).where(Scene.project_id == project_id))).scalars().all()
    chars = (await db.execute(select(Character).where(Character.project_id == project_id))).scalars().all()
    shots = (await db.execute(select(Shot).where(Shot.project_id == project_id))).scalars().all()
    b_res = (await db.execute(select(Budget).where(Budget.project_id == project_id).order_by(desc(Budget.created_at)))).scalars().first()
    s_res = (await db.execute(select(Script).where(Script.project_id == project_id).order_by(desc(Script.created_at)))).scalars().first()
    translations = (await db.execute(select(Translation).where(Translation.project_id == project_id))).scalars().all()
    storyboard_frames = (await db.execute(select(StoryboardFrame).where(StoryboardFrame.project_id == project_id))).scalars().all()

    scenes_data = [{"scene_number": s.scene_number, "location": s.location_name} for s in scenes]
    chars_data = [{"name": c.name} for c in chars]
    shots_data = [{"shot_type": sh.shot_type, "reason": sh.reason} for sh in shots]
    budget_tot = b_res.total_budget if b_res else 0.0
    screenplay = s_res.enhanced_content if s_res else ""
    translated_text = "\n\n".join(t.translated_screenplay for t in translations)

    eval_result = EvaluationEngine.run_benchmark_evaluation(
        predicted_scenes=scenes_data,
        predicted_characters=chars_data,
        predicted_budget_total=budget_tot,
        predicted_shots=shots_data,
        translated_text=translated_text,
        screenplay_text=screenplay,
        predicted_storyboard_count=len(storyboard_frames),
        expected_storyboard_count=min(len(shots), 6),
    )

    # Persist
    run = EvaluationRun(
        project_id=project_id,
        run_name=eval_result["run_name"],
        dataset_name=eval_result["dataset_name"],
        overall_score=eval_result["overall_score"],
        script_score=eval_result["script_score"],
        scene_score=eval_result["scene_score"],
        character_score=eval_result["character_score"],
        translation_score=eval_result["translation_score"],
        camera_score=eval_result["camera_score"],
        budget_score=eval_result["budget_score"],
        storyboard_score=eval_result["storyboard_score"],
        target_achieved=eval_result["target_achieved"],
        metrics_detail=eval_result["metrics_detail"],
        module_weaknesses=eval_result["module_weaknesses"]
    )
    db.add(run)

    # Update project score
    p_stmt = select(Project).where(Project.id == project_id)
    project = (await db.execute(p_stmt)).scalar_one_or_none()
    if project:
        project.ai_quality_score = eval_result["overall_score"]

    await db.commit()
    await db.refresh(run)
    return run


@router.get("/{project_id}/reviews", response_model=List[ReviewerFeedbackResponse])
async def list_reviewer_feedback(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(ReviewerFeedback).where(ReviewerFeedback.project_id == project_id).order_by(desc(ReviewerFeedback.created_at))
    return (await db.execute(stmt)).scalars().all()


@router.post("/{project_id}/reviews", response_model=ReviewerFeedbackResponse, status_code=status.HTTP_201_CREATED)
async def submit_reviewer_feedback(
    project_id: str,
    data: ReviewerFeedbackCreate,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Project).where(Project.id == project_id)
    project = (await db.execute(stmt)).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    fb = ReviewerFeedback(
        project_id=project_id,
        reviewer_name=data.reviewer_name,
        accuracy_score=data.accuracy_score,
        relevance_score=data.relevance_score,
        consistency_score=data.consistency_score,
        quality_score=data.quality_score,
        translation_score=data.translation_score,
        camera_score=data.camera_score,
        notes=data.notes
    )
    db.add(fb)
    await db.commit()
    await db.refresh(fb)
    return fb
