from fastapi import APIRouter
from app.api.v1 import (
    projects,
    scripts,
    production,
    translations,
    storyboard,
    continuity,
    evaluation,
    rag,
    export,
    jobs,
    assistant,
)
from app.core.config import settings
from app.services.ai.factory import get_llm_provider

api_router = APIRouter()

api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(scripts.router, prefix="/projects", tags=["Scripts"])
api_router.include_router(production.router, prefix="/projects", tags=["Production Management"])
api_router.include_router(translations.router, prefix="/projects", tags=["Translations"])
api_router.include_router(storyboard.router, prefix="/projects", tags=["Storyboard"])
api_router.include_router(continuity.router, prefix="/projects", tags=["Continuity"])
api_router.include_router(evaluation.router, prefix="/projects", tags=["Evaluation & Review"])
api_router.include_router(export.router, prefix="/projects", tags=["Export"])
api_router.include_router(jobs.router, tags=["Generation Jobs"])
api_router.include_router(rag.router, prefix="/rag", tags=["RAG Knowledge Base"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["FilmGPT Assistant"])


@api_router.get("/health", tags=["Health"])
async def health_check():
    llm_configured = bool(settings.LLM_API_KEY) and not settings.DEMO_MODE
    try:
        model_name = get_llm_provider().model_name
    except Exception:
        model_name = settings.LLM_MODEL
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "demo_mode": settings.DEMO_MODE,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": model_name,
        "llm_configured": llm_configured,
        "assistant_enabled": True,
    }
