"""LangGraph workflow for the Final Production Pack.

The graph validates and assembles *saved* project artifacts. It never invents
scenes, budgets, or scores. A project is marked ``ready`` only after every
required step passes.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional, TypedDict

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, OperationalError

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models import GenerationJob, Project
from app.services.pack_service import assemble_pack_data, compute_readiness

logger = logging.getLogger(__name__)

TOTAL_STEPS = 3


class FilmProductionState(TypedDict, total=False):
    project_id: str
    job_id: str
    project_title: str
    readiness: Dict[str, Any]
    package: Dict[str, Any]
    result_payload: Dict[str, Any]
    current_step: int
    progress: int
    message: str
    status: str
    error: str


def checkpoint_db_path() -> str:
    override = settings.LANGGRAPH_CHECKPOINT_DB or os.getenv("LANGGRAPH_CHECKPOINT_DB")
    if override:
        return override

    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        raw = url.split("///", 1)[-1] if "///" in url else url.split("//", 1)[-1]
        raw = raw.split("?", 1)[0]
        if raw and raw != ":memory:":
            base, _ = os.path.splitext(raw)
            return f"{base}.checkpoints.db"
    return "./langgraph_checkpoints.db"


async def _update_job(
    db,
    job_id: Optional[str],
    *,
    step: int,
    progress: int,
    message: str,
    status: Optional[str] = None,
    error: Optional[str] = None,
    result_payload: Optional[Dict[str, Any]] = None,
) -> None:
    if not job_id:
        return
    job = (
        await db.execute(select(GenerationJob).where(GenerationJob.id == job_id))
    ).scalar_one_or_none()
    if not job:
        return
    job.current_step = step
    job.progress_percentage = progress
    job.message = message[:255]
    if status:
        job.status = status
    if error is not None:
        job.error_message = error[:4000]
    if result_payload is not None:
        job.result_payload = result_payload
    await db.commit()


def _progress(step: int, progress: int, message: str) -> Dict[str, Any]:
    return {
        "current_step": step,
        "progress": progress,
        "message": message,
        "status": "processing",
    }


async def validate_node(state: FilmProductionState) -> Dict[str, Any]:
    message = (
        "Step 1/3 - Validating the screenplay, non-empty scenes, budget line "
        "items, and budget arithmetic"
    )
    async with AsyncSessionLocal() as db:
        readiness = await compute_readiness(db, state["project_id"])
        if not readiness["ready"]:
            raise ValueError(
                "Production pack is not ready. Missing: " + ", ".join(readiness["missing"])
            )

        project = readiness["project"]
        project.status = "processing"
        await _update_job(db, state.get("job_id"), step=1, progress=30, message=message)
        await db.commit()

    return {
        "project_title": readiness["project"].title,
        "readiness": {
            "ready": readiness["ready"],
            "steps": readiness["steps"],
            "missing": readiness["missing"],
        },
        **_progress(1, 30, message),
    }


async def assemble_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 2/3 - Assembling and persisting the production dossier"
    async with AsyncSessionLocal() as db:
        data = await assemble_pack_data(db, state["project_id"])
        await _update_job(db, state.get("job_id"), step=2, progress=70, message=message)

    payload = {
        "project_id": state["project_id"],
        "title": data["title"],
        "status": "processing",
        "scenes_count": len(data["scenes"]),
        "budget_total": data["budget"]["total_budget"],
        "currency_symbol": data["budget"]["currency_symbol"],
        "readiness_steps": data["readiness"]["steps"],
        "model_used": data["model_used"],
        "demo_mode": data["demo_mode"],
        "generated_at": data["generated_at"],
    }
    return {
        "package": data,
        "result_payload": payload,
        **_progress(2, 70, message),
    }


async def finalize_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 3/3 - Marking the project READY"
    readiness = state.get("readiness") or {}
    if not readiness.get("ready"):
        missing = ", ".join(readiness.get("missing") or ["required artifacts"])
        raise ValueError(f"Refusing to mark READY. Missing: {missing}")

    payload = dict(state.get("result_payload", {}))
    package = state.get("package") or {}
    if not payload or not package:
        raise ValueError("Refusing to mark READY: the dossier was not assembled.")
    payload["status"] = "ready"
    payload["package"] = package
    payload["package_persisted"] = True

    async with AsyncSessionLocal() as db:
        project = (
            await db.execute(select(Project).where(Project.id == state["project_id"]))
        ).scalar_one_or_none()
        if project:
            project.status = "ready"
            project.production_readiness = 100.0

        await _update_job(
            db,
            state.get("job_id"),
            step=TOTAL_STEPS,
            progress=100,
            message=message,
            status="completed",
            result_payload=payload,
        )
        await db.commit()

    return {
        "result_payload": payload,
        "status": "completed",
        "current_step": TOTAL_STEPS,
        "progress": 100,
        "message": message,
    }


def _route(state: FilmProductionState) -> str:
    return "failed" if state.get("error") else "continue"


_RETRYABLE = (OperationalError, DBAPIError, TimeoutError, ConnectionError, OSError)


def _guarded(node_name: str, fn):
    async def wrapper(state: FilmProductionState) -> Dict[str, Any]:
        try:
            return await fn(state)
        except _RETRYABLE:
            raise
        except Exception as exc:
            logger.exception("Production pack node %s failed", node_name)
            message = f"Pack failed at {node_name}: {exc}"
            try:
                async with AsyncSessionLocal() as db:
                    await _update_job(
                        db,
                        state.get("job_id"),
                        step=state.get("current_step", 0),
                        progress=state.get("progress", 0),
                        message=message,
                        status="failed",
                        error=str(exc),
                    )
            except Exception:
                logger.exception("Could not persist failure for job %s", state.get("job_id"))
            return {"error": str(exc), "status": "failed", "message": message}

    return wrapper


def build_production_graph():
    builder = StateGraph(FilmProductionState)
    retry = RetryPolicy(max_attempts=2, retry_on=_RETRYABLE)

    nodes = {
        "validate": validate_node,
        "assemble": assemble_node,
        "finalize": finalize_node,
    }
    for name, fn in nodes.items():
        builder.add_node(name, _guarded(name, fn), retry_policy=retry)

    builder.add_edge(START, "validate")
    builder.add_conditional_edges(
        "validate", _route, {"continue": "assemble", "failed": END}
    )
    builder.add_conditional_edges(
        "assemble", _route, {"continue": "finalize", "failed": END}
    )
    builder.add_edge("finalize", END)
    return builder


async def run_production_graph(project_id: str, job_id: Optional[str] = None) -> Dict[str, Any]:
    initial_state: FilmProductionState = {
        "project_id": project_id,
        "job_id": job_id or "",
        "current_step": 0,
        "progress": 0,
        "message": "Initializing production pack",
        "status": "processing",
    }
    config = {"configurable": {"thread_id": job_id or project_id}}

    try:
        async with AsyncSqliteSaver.from_conn_string(checkpoint_db_path()) as saver:
            graph = build_production_graph().compile(checkpointer=saver)
            final_state = await graph.ainvoke(initial_state, config)
    except Exception as exc:
        logger.exception("Production pack graph crashed for project %s", project_id)
        if job_id:
            try:
                async with AsyncSessionLocal() as db:
                    await _update_job(
                        db,
                        job_id,
                        step=0,
                        progress=0,
                        message=f"Pack crashed: {exc}",
                        status="failed",
                        error=str(exc),
                    )
            except Exception:
                logger.exception("Could not persist crash for job %s", job_id)
        raise

    if final_state.get("status") == "failed":
        logger.error(
            "Production pack failed for project %s: %s",
            project_id,
            final_state.get("error"),
        )
    return final_state
