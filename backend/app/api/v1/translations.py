from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db
from app.models import Project, Script, Translation
from app.schemas import TranslationRequest, TranslationResponse
from app.services.multilingual_engine import MultilingualEngine

router = APIRouter()


@router.get("/{project_id}/translations", response_model=List[TranslationResponse])
async def list_translations(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Translation).where(Translation.project_id == project_id).order_by(desc(Translation.created_at))
    translations = (await db.execute(stmt)).scalars().all()
    return translations


@router.post("/{project_id}/translations", response_model=TranslationResponse)
async def generate_translation(
    project_id: str,
    req: TranslationRequest,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Script).where(Script.project_id == project_id).order_by(desc(Script.created_at))
    script = (await db.execute(stmt)).scalars().first()
    if not script:
        raise HTTPException(status_code=404, detail="No script available for translation")

    content_to_translate = script.enhanced_content or script.raw_content

    engine = MultilingualEngine()
    result = await engine.translate_screenplay(
        screenplay_text=content_to_translate,
        source_lang="en",
        target_lang=req.target_language
    )

    t_obj = Translation(
        project_id=project_id,
        original_language="en",
        target_language=req.target_language,
        translated_screenplay=result["translated_screenplay"],
        quality_score=result["quality_score"],
        terminology_warnings=result["terminology_warnings"],
        consistency_warnings=result["consistency_warnings"],
        issues=result["issues"]
    )
    db.add(t_obj)
    await db.commit()
    await db.refresh(t_obj)

    return t_obj
