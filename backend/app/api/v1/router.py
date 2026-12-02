from fastapi import APIRouter

from app.api.v1 import assistant, breakdown, budget, dashboard, jobs, pack, projects, scripts
from app.core.config import settings
from app.services.ai.factory import get_llm_provider

api_router = APIRouter()

api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(scripts.router, prefix="/projects", tags=["Screenplay"])
api_router.include_router(breakdown.router, prefix="/projects", tags=["Screen Breakdown"])
api_router.include_router(budget.router, prefix="/projects", tags=["Budget Estimator"])
api_router.include_router(pack.router, prefix="/projects", tags=["Final Production Pack"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(jobs.router, tags=["Generation Jobs"])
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
