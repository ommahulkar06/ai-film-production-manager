import logging
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """Backwards-compatible facade over the LangGraph production workflow.

    The ``db`` argument is retained so existing callers keep working. Graph
    nodes open their own short-lived sessions; no ORM object is shared with
    LangGraph state or with the background task's session.
    """

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db

    async def run_full_pipeline(self, project_id: str, job_id: Optional[str] = None) -> Dict[str, Any]:
        from app.services.production_graph import run_production_graph

        return await run_production_graph(project_id=project_id, job_id=job_id)
