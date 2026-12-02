from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db
from app.core.config import settings
from app.models import Project, Script
from app.schemas import ScriptInput, ScriptResponse
from app.services.file_extractor import FileExtractor
from app.services.script_preprocessor import ScriptPreprocessor
from app.services.ai.factory import get_speech_provider

router = APIRouter()


@router.post("/{project_id}/scripts", response_model=ScriptResponse, status_code=status.HTTP_201_CREATED)
async def submit_script_text(
    project_id: str,
    data: ScriptInput,
    db: AsyncSession = Depends(get_db),
):
    project = (
        await db.execute(select(Project).where(Project.id == project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if not data.content.strip():
        raise HTTPException(status_code=400, detail="Script content cannot be empty.")

    preprocessed = ScriptPreprocessor.process(data.content)

    script = Script(
        project_id=project_id,
        raw_content=data.content,
        source_type=data.source_type,
        file_name=data.file_name,
        detected_language=preprocessed["detected_language"],
    )
    db.add(script)
    await db.commit()
    await db.refresh(script)
    return script


@router.post("/{project_id}/scripts/upload", response_model=ScriptResponse)
async def upload_script_file(
    project_id: str,
    file: UploadFile = File(...),
    source_type: str = Form("upload_file"),
    db: AsyncSession = Depends(get_db),
):
    project = (
        await db.execute(select(Project).where(Project.id == project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    file_bytes = await file.read()
    filename = file.filename or "uploaded_script.txt"

    if len(file_bytes) > settings.UPLOAD_MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the {settings.UPLOAD_MAX_BYTES} byte upload limit.",
        )

    is_audio = any(
        filename.lower().endswith(ext)
        for ext in [".mp3", ".wav", ".m4a", ".ogg", ".webm"]
    )

    if is_audio:
        speech_provider = get_speech_provider()
        content = await speech_provider.transcribe_audio(file_bytes, filename)
        source_type = "voice"
    else:
        content = FileExtractor.extract_text(file_bytes, filename)

    if not content.strip():
        raise HTTPException(status_code=400, detail="Could not extract readable text from file.")

    preprocessed = ScriptPreprocessor.process(content)

    script = Script(
        project_id=project_id,
        raw_content=content,
        source_type=source_type,
        file_name=filename,
        detected_language=preprocessed["detected_language"],
    )
    db.add(script)
    await db.commit()
    await db.refresh(script)
    return script


@router.get("/{project_id}/scripts", response_model=ScriptResponse)
async def get_active_script(project_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Script).where(Script.project_id == project_id).order_by(desc(Script.created_at))
    script = (await db.execute(stmt)).scalars().first()
    if not script:
        raise HTTPException(status_code=404, detail="No script found for project")
    return script
