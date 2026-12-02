import json
import logging
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal, get_db
from app.models import GenerationJob, Project, Script
from app.schemas import (
    ConversationCreate,
    ConversationResponse,
    ConversationSummary,
    ConversationUpdate,
    JobStatusResponse,
    MessageCreate,
    MessageRegenerateRequest,
    MessageResponse,
    MessageSendResponse,
    ProductionActionRequest,
    ProductionActionResponse,
)
from app.services.assistant_service import AssistantError, AssistantService
from app.services.assistant_service import _message_payload  # shared SSE payload shape
from app.api.v1.pack import run_pack_task
from app.services.pack_service import compute_readiness

router = APIRouter()
logger = logging.getLogger(__name__)


def _conversation_payload(conversation, messages=None) -> ConversationResponse:
    return ConversationResponse(
        id=conversation.id,
        project_id=conversation.project_id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[MessageResponse.model_validate(m) for m in (messages or [])],
    )


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(data: ConversationCreate, db: AsyncSession = Depends(get_db)):
    service = AssistantService()
    try:
        conversation = await service.create_conversation(
            db, title=data.title, project_id=data.project_id
        )
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    return _conversation_payload(conversation)


@router.get("/conversations", response_model=List[ConversationSummary])
async def list_conversations(limit: int = 50, db: AsyncSession = Depends(get_db)):
    service = AssistantService()
    conversations = await service.list_conversations(db, limit=min(max(limit, 1), 100))
    return [ConversationSummary.model_validate(c) for c in conversations]


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: str, db: AsyncSession = Depends(get_db)):
    service = AssistantService()
    try:
        conversation = await service.get_conversation(db, conversation_id)
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    messages = await service.get_messages(db, conversation)
    return _conversation_payload(conversation, messages)


@router.patch("/conversations/{conversation_id}", response_model=ConversationSummary)
async def rename_conversation(
    conversation_id: str,
    data: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = AssistantService()
    try:
        conversation = await service.rename_conversation(db, conversation_id, data.title)
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    return ConversationSummary.model_validate(conversation)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: str, db: AsyncSession = Depends(get_db)):
    service = AssistantService()
    try:
        await service.delete_conversation(db, conversation_id)
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    return None


@router.post("/conversations/{conversation_id}/messages", response_model=MessageSendResponse)
async def send_message(
    conversation_id: str,
    data: MessageCreate,
    db: AsyncSession = Depends(get_db),
):
    service = AssistantService()
    try:
        conversation = await service.get_conversation(db, conversation_id)
        user_message, assistant_message = await service.send_message(
            db, conversation, data.content, project_id=data.project_id
        )
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    return MessageSendResponse(
        conversation=ConversationSummary.model_validate(conversation),
        user_message=MessageResponse.model_validate(user_message),
        assistant_message=MessageResponse.model_validate(assistant_message),
    )


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(
    conversation_id: str,
    data: MessageCreate,
    db: AsyncSession = Depends(get_db),
):
    service = AssistantService()
    try:
        await service.get_conversation(db, conversation_id)
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))

    async def event_generator():
        # The request-scoped session can close before a streaming response ends,
        # so the generator owns its own short-lived session.
        async with AsyncSessionLocal() as stream_db:
            stream_service = AssistantService()
            conversation = await stream_service.get_conversation(stream_db, conversation_id)
            async for event in stream_service.stream_message(
                stream_db, conversation, data.content, project_id=data.project_id
            ):
                yield f"data: {json.dumps(event, default=str)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/conversations/{conversation_id}/regenerate", response_model=MessageSendResponse)
async def regenerate_message(
    conversation_id: str,
    data: MessageRegenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AssistantService()
    try:
        conversation = await service.get_conversation(db, conversation_id)
        user_message, assistant_message = await service.regenerate_last(
            db, conversation, project_id=data.project_id
        )
    except AssistantError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    return MessageSendResponse(
        conversation=ConversationSummary.model_validate(conversation),
        user_message=MessageResponse.model_validate(user_message),
        assistant_message=MessageResponse.model_validate(assistant_message),
    )


@router.post("/actions/production-pack", response_model=ProductionActionResponse)
async def confirm_production_pack(
    data: ProductionActionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    project = (
        await db.execute(select(Project).where(Project.id == data.project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    script = (
        await db.execute(
            select(Script)
            .where(Script.project_id == data.project_id)
            .order_by(Script.created_at.desc())
        )
    ).scalars().first()
    if not script:
        raise HTTPException(status_code=400, detail="Add a script before generating a production pack.")

    if not data.confirm:
        return ProductionActionResponse(
            requires_confirmation=True,
            message=(
                "This will assemble the Final Production Pack from your saved screenplay, "
                "breakdown, and budget. Confirm to continue."
            ),
        )

    readiness = await compute_readiness(db, data.project_id)
    if not readiness["ready"]:
        raise HTTPException(
            status_code=400,
            detail="Production pack is not ready. Missing: "
            + ", ".join(readiness["missing"]),
        )

    job = GenerationJob(
        project_id=data.project_id,
        job_type="final_production_pack",
        status="processing",
        current_step=1,
        total_steps=3,
        progress_percentage=5,
        message="Step 1/3 - Confirmed from FilmGPT assistant",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    background_tasks.add_task(run_pack_task, data.project_id, job.id)

    return ProductionActionResponse(
        requires_confirmation=False,
        message="Production pack started.",
        job=JobStatusResponse(
            job_id=job.id,
            project_id=job.project_id,
            job_type=job.job_type,
            status=job.status,
            current_step=job.current_step,
            total_steps=job.total_steps,
            progress_percentage=job.progress_percentage,
            message=job.message,
        ),
    )
