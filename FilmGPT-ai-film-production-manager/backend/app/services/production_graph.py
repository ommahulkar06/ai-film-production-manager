"""LangGraph-orchestrated film production workflow.

The graph is the source of truth for the 10-step production package. Every
value stored in ``FilmProductionState`` is JSON-serializable, checkpoints are
persisted through ``AsyncSqliteSaver``, and each node owns a short-lived DB
session so no live SQLAlchemy object ever enters graph state.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from sqlalchemy import delete, select
from sqlalchemy.exc import DBAPIError, OperationalError

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models import (
    Budget,
    BudgetItem,
    CastMember,
    Character,
    ContinuityIssue,
    CrewMember,
    EquipmentItem,
    EvaluationRun,
    GenerationJob,
    Location,
    OptimizationRecommendation,
    Project,
    Schedule,
    ScheduleDay,
    Scene,
    Script,
    Shot,
    StoryboardFrame,
    Translation,
)
from app.schemas import ShotSchema
from app.services.ai.factory import get_llm_provider
from app.services.budget_engine import BudgetEngine
from app.services.camera_planner import CameraPlanner
from app.services.continuity_checker import ContinuityChecker
from app.services.evaluation_engine import EvaluationEngine
from app.services.llm_analyzer import LLMAnalyzer
from app.services.multilingual_engine import MultilingualEngine
from app.services.production_planner import ProductionPlanner
from app.services.rag.vector_store import RAGVectorStore
from app.services.screenplay_engine import ScreenplayEngine
from app.services.storyboard_generator import StoryboardGenerator

logger = logging.getLogger(__name__)

TOTAL_STEPS = 10
STORYBOARD_KEY_FRAME_LIMIT = 6


class FilmProductionState(TypedDict, total=False):
    # Identity
    project_id: str
    job_id: str
    project_title: str
    genre: str
    raw_script: str

    # Artifacts (plain dicts / lists / primitives only)
    analysis: Dict[str, Any]
    enhanced_screenplay: str
    changes_made: List[Dict[str, Any]]
    characters: List[Dict[str, Any]]
    locations: List[Dict[str, Any]]
    scenes: List[Dict[str, Any]]
    shots: List[Dict[str, Any]]
    schedule: Dict[str, Any]
    budget: Dict[str, Any]
    translations: Dict[str, str]
    translation_text: str
    continuity_issues: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    storyboard_count: int
    expected_storyboard_count: int
    evaluation: Dict[str, Any]

    # Progress / outcome
    current_step: int
    progress: int
    message: str
    status: str
    error: str
    readiness: float
    quality_score: float
    ai_metadata: List[Dict[str, Any]]
    result_payload: Dict[str, Any]


def checkpoint_db_path() -> str:
    """Resolve a SQLite file for LangGraph checkpoints next to the app DB."""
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
    job = (await db.execute(select(GenerationJob).where(GenerationJob.id == job_id))).scalar_one_or_none()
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


def _progress(state: FilmProductionState, step: int, progress: int, message: str) -> Dict[str, Any]:
    return {
        "current_step": step,
        "progress": progress,
        "message": message,
        "status": "processing",
    }


def _provider_metadata(provider) -> Dict[str, Any]:
    return {
        "model": provider.model_name,
        "provider": provider.provider_name,
    }


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------


async def load_node(state: FilmProductionState) -> Dict[str, Any]:
    async with AsyncSessionLocal() as db:
        project = (
            await db.execute(select(Project).where(Project.id == state["project_id"]))
        ).scalar_one_or_none()
        if not project:
            raise ValueError(f"Project {state['project_id']} not found")

        script = (
            await db.execute(
                select(Script)
                .where(Script.project_id == project.id)
                .order_by(Script.created_at.desc())
            )
        ).scalars().first()
        if not script:
            raise ValueError(f"No script found for project {project.id}")

        project.status = "processing"
        await db.commit()

        message = "Step 1/10 - Loading project, script, and provider configuration"
        await _update_job(db, state.get("job_id"), step=1, progress=5, message=message)

        return {
            "project_title": project.title,
            "genre": project.genre or "Drama",
            "raw_script": script.raw_content,
            **_progress(state, 1, 5, message),
        }


async def analyze_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 1/10 - Analyzing script structure, characters, and locations"
    analyzer = LLMAnalyzer()
    analysis = await analyzer.analyze_script(state["raw_script"], state.get("project_title", "Untitled Project"))
    data = analysis.model_dump()

    async with AsyncSessionLocal() as db:
        await _update_job(db, state.get("job_id"), step=1, progress=10, message=message)

    return {
        "analysis": data,
        "ai_metadata": [*state.get("ai_metadata", []), {**_provider_metadata(analyzer.llm), "stage": "analysis"}],
        **_progress(state, 1, 10, message),
    }


async def enhance_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 2/10 - Enhancing screenplay to industry master-scene format"
    engine = ScreenplayEngine()
    result = await engine.enhance_screenplay(state["raw_script"])

    async with AsyncSessionLocal() as db:
        script = (
            await db.execute(
                select(Script)
                .where(Script.project_id == state["project_id"])
                .order_by(Script.created_at.desc())
            )
        ).scalars().first()
        if script:
            script.enhanced_content = result["enhanced_screenplay"]
            script.changes_made = result["changes_made"]
        await _update_job(db, state.get("job_id"), step=2, progress=20, message=message)
        await db.commit()

    metadata = {
        "model": result.get("model"),
        "provider": result.get("provider"),
        "stage": "screenplay_enhancement",
        "used_fallback": result.get("used_fallback", False),
        "usage": result.get("usage", {}),
    }
    return {
        "enhanced_screenplay": result["enhanced_screenplay"],
        "changes_made": result["changes_made"],
        "ai_metadata": [*state.get("ai_metadata", []), metadata],
        **_progress(state, 2, 20, message),
    }


async def breakdown_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 3/10 - Persisting scenes, characters, and locations"
    analysis = state["analysis"]
    project_id = state["project_id"]

    async with AsyncSessionLocal() as db:
        await db.execute(delete(Scene).where(Scene.project_id == project_id))
        await db.execute(delete(Character).where(Character.project_id == project_id))
        await db.execute(delete(Location).where(Location.project_id == project_id))

        for ch in analysis.get("characters", []):
            db.add(
                Character(
                    project_id=project_id,
                    name=ch["name"],
                    role_type=ch.get("role_type", "Lead"),
                    description=ch.get("description"),
                    age=ch.get("age"),
                    wardrobe_notes=ch.get("wardrobe_notes"),
                    scenes_present=ch.get("scenes_present", []),
                )
            )

        for loc in analysis.get("locations", []):
            db.add(
                Location(
                    project_id=project_id,
                    name=loc["name"],
                    int_ext=loc.get("int_ext", "INT"),
                    description=loc.get("description"),
                    scene_count=loc.get("scene_count", 1),
                    estimated_cost=loc.get("estimated_cost", 15000.0),
                )
            )

        for sc in analysis.get("scenes", []):
            db.add(
                Scene(
                    project_id=project_id,
                    scene_id=sc["scene_id"],
                    scene_number=sc["scene_number"],
                    heading=sc["heading"],
                    int_ext=sc.get("int_ext", "INT"),
                    location_name=sc["location"],
                    time_of_day=sc.get("time", "Night"),
                    duration_estimate=sc.get("duration_estimate", "1 min 30 sec"),
                    action_description=sc.get("action_description"),
                    dialogue_summary=sc.get("dialogue_summary"),
                    characters=sc.get("characters", []),
                    extras=sc.get("extras", []),
                    props=sc.get("props", []),
                    wardrobe=sc.get("wardrobe", []),
                    vehicles=sc.get("vehicles", []),
                    lighting_needs=sc.get("lighting_needs", ""),
                    sound_needs=sc.get("sound_needs", ""),
                    vfx=sc.get("vfx", "None"),
                    sfx=sc.get("sfx", "None"),
                    makeup=sc.get("makeup", "Natural"),
                    difficulty=sc.get("difficulty", "Medium"),
                    special_equipment=sc.get("special_equipment", ""),
                    weather=sc.get("weather_requirement", ""),
                    continuity_requirements=sc.get("continuity_requirements", ""),
                    order_index=sc.get("scene_number", 1),
                )
            )

        await _update_job(db, state.get("job_id"), step=3, progress=30, message=message)
        await db.commit()

    return {
        "characters": analysis.get("characters", []),
        "locations": analysis.get("locations", []),
        "scenes": analysis.get("scenes", []),
        **_progress(state, 3, 30, message),
    }


async def camera_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 4/10 - Planning camera angles, movement, and lens rationale"
    project_id = state["project_id"]

    async with AsyncSessionLocal() as db:
        rag_store = RAGVectorStore(db)
        rag_results = await rag_store.search("cinematography shot choices lenses lighting", top_k=2)
        rag_context = "\n".join(r["text"] for r in rag_results)

        planner = CameraPlanner(rag_context=rag_context)
        await db.execute(delete(Shot).where(Shot.project_id == project_id))

        db_scenes = (
            await db.execute(
                select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number)
            )
        ).scalars().all()

        persisted_shots: List[Dict[str, Any]] = []
        for db_scene in db_scenes:
            planned = await planner.plan_shots_for_scene(
                scene_id=db_scene.scene_id,
                scene_number=db_scene.scene_number,
                heading=db_scene.heading,
                action=db_scene.action_description or "",
                characters=db_scene.characters or [],
            )
            for shot in planned:
                db_shot = Shot(
                    scene_id=db_scene.id,
                    project_id=project_id,
                    shot_number=shot.shot_number,
                    shot_type=shot.shot_type,
                    framing=shot.framing,
                    camera_angle=shot.camera_angle,
                    camera_movement=shot.camera_movement,
                    lens=shot.lens,
                    composition=shot.composition,
                    lighting=shot.lighting,
                    depth_of_field=shot.depth_of_field,
                    subject=shot.subject,
                    purpose=shot.purpose,
                    reason=shot.reason,
                )
                db.add(db_shot)
                await db.flush()
                persisted_shots.append(
                    {
                        **shot.model_dump(),
                        "id": db_shot.id,
                        "scene_id": db_scene.scene_id,
                        "db_scene_id": db_scene.id,
                    }
                )

        await _update_job(db, state.get("job_id"), step=4, progress=40, message=message)
        await db.commit()

    return {
        "shots": persisted_shots,
        "ai_metadata": [
            *state.get("ai_metadata", []),
            {**_provider_metadata(planner.llm), "stage": "camera_planning"},
        ],
        **_progress(state, 4, 40, message),
    }


async def schedule_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 5/10 - Optimizing shooting schedule and resource allocation"
    project_id = state["project_id"]
    scenes = state.get("scenes", [])
    schedule_data = ProductionPlanner.generate_schedule(scenes)

    async with AsyncSessionLocal() as db:
        await db.execute(delete(Schedule).where(Schedule.project_id == project_id))
        await db.execute(delete(CastMember).where(CastMember.project_id == project_id))
        await db.execute(delete(CrewMember).where(CrewMember.project_id == project_id))
        await db.execute(delete(EquipmentItem).where(EquipmentItem.project_id == project_id))

        schedule = Schedule(
            project_id=project_id,
            total_shooting_days=schedule_data["total_shooting_days"],
            optimization_notes=schedule_data["optimization_notes"],
        )
        db.add(schedule)
        await db.flush()

        for day in schedule_data["days"]:
            db.add(
                ScheduleDay(
                    schedule_id=schedule.id,
                    day_number=day["day_number"],
                    date_label=day["date_label"],
                    location_name=day["location_name"],
                    scene_ids=day["scene_ids"],
                    character_names=day["character_names"],
                    equipment_summary=day["equipment_summary"],
                    estimated_hours=day["estimated_hours"],
                    notes=day["notes"],
                )
            )

        cast_list, crew_list = ProductionPlanner.plan_cast_and_crew(
            state.get("characters", []), schedule_data["total_shooting_days"]
        )
        for member in cast_list:
            db.add(
                CastMember(
                    project_id=project_id,
                    character_name=member.character_name,
                    role_type=member.role_type,
                    actor_suggested=member.actor_suggested,
                    shooting_days=member.shooting_days,
                    notes=member.notes,
                )
            )
        for member in crew_list:
            db.add(
                CrewMember(
                    project_id=project_id,
                    department=member.department,
                    role=member.role,
                    days_required=member.days_required,
                    notes=member.notes,
                )
            )

        for item in ProductionPlanner.generate_equipment_list(scenes):
            db.add(
                EquipmentItem(
                    project_id=project_id,
                    category=item.category,
                    item_name=item.item_name,
                    quantity=item.quantity,
                    daily_rate=item.daily_rate,
                    notes=item.notes,
                )
            )

        await _update_job(db, state.get("job_id"), step=5, progress=50, message=message)
        await db.commit()

    return {"schedule": schedule_data, **_progress(state, 5, 50, message)}


async def budget_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 6/10 - Calculating deterministic budget breakdown"
    project_id = state["project_id"]
    characters = state.get("characters", [])
    schedule = state.get("schedule", {})

    budget_calc = BudgetEngine.calculate_budget(
        shooting_days=schedule.get("total_shooting_days", 1),
        lead_actors_count=len([c for c in characters if c.get("role_type") == "Lead"]) or 1,
        supporting_actors_count=len([c for c in characters if c.get("role_type") != "Lead"]),
        locations_count=len(state.get("locations", [])) or 1,
    )

    async with AsyncSessionLocal() as db:
        await db.execute(delete(Budget).where(Budget.project_id == project_id))
        budget = Budget(
            project_id=project_id,
            currency=budget_calc["currency"],
            currency_symbol=budget_calc["currency_symbol"],
            subtotal=budget_calc["subtotal"],
            contingency_percentage=budget_calc["contingency_percentage"],
            contingency_amount=budget_calc["contingency_amount"],
            total_budget=budget_calc["total_budget"],
            low_budget=budget_calc["low_budget"],
            high_budget=budget_calc["high_budget"],
            assumptions=budget_calc["assumptions"],
        )
        db.add(budget)
        await db.flush()

        for item in budget_calc["items"]:
            db.add(
                BudgetItem(
                    budget_id=budget.id,
                    category=item["category"],
                    item_name=item["item_name"],
                    quantity=item["quantity"],
                    unit=item["unit"],
                    unit_rate=item["unit_rate"],
                    total_cost=item["total_cost"],
                    notes=item.get("notes"),
                )
            )

        await _update_job(db, state.get("job_id"), step=6, progress=60, message=message)
        await db.commit()

    return {"budget": budget_calc, **_progress(state, 6, 60, message)}


async def translate_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 7/10 - Generating multilingual screenplays"
    project_id = state["project_id"]
    engine = MultilingualEngine()
    screenplay = state.get("enhanced_screenplay") or state["raw_script"]
    translations: Dict[str, str] = {}

    async with AsyncSessionLocal() as db:
        await db.execute(delete(Translation).where(Translation.project_id == project_id))
        for lang in ["hi", "mr"]:
            result = await engine.translate_screenplay(
                screenplay_text=screenplay,
                source_lang="en",
                target_lang=lang,
            )
            translations[lang] = result["translated_screenplay"]
            db.add(
                Translation(
                    project_id=project_id,
                    original_language=result["original_language"],
                    target_language=result["target_language"],
                    translated_screenplay=result["translated_screenplay"],
                    quality_score=result["quality_score"],
                    terminology_warnings=result["terminology_warnings"],
                    consistency_warnings=result["consistency_warnings"],
                    issues=result["issues"],
                )
            )

        await _update_job(db, state.get("job_id"), step=7, progress=70, message=message)
        await db.commit()

    return {
        "translations": translations,
        "translation_text": "\n\n".join(translations.values()),
        **_progress(state, 7, 70, message),
    }


async def storyboard_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 8/10 - Synthesizing cinematic storyboard keyframes"
    project_id = state["project_id"]
    shots = state.get("shots", [])
    key_shots = shots[:STORYBOARD_KEY_FRAME_LIMIT]
    generator = StoryboardGenerator()

    async with AsyncSessionLocal() as db:
        await db.execute(delete(StoryboardFrame).where(StoryboardFrame.project_id == project_id))

        generated = 0
        for shot_data in key_shots:
            shot = ShotSchema.model_validate(shot_data)
            frame = await generator.generate_frame(
                scene_id=shot_data["scene_id"],
                shot=shot,
                genre=state.get("genre", "Drama"),
            )
            db.add(
                StoryboardFrame(
                    project_id=project_id,
                    scene_id=frame["scene_id"],
                    shot_id=frame["shot_id"],
                    shot_number=frame["shot_number"],
                    prompt=frame["prompt"],
                    visual_description=frame["visual_description"],
                    camera=frame["camera"],
                    angle=frame["angle"],
                    lighting=frame["lighting"],
                    style=frame["style"],
                    image_url=frame["image_url"],
                    generation_status=frame["generation_status"],
                )
            )
            generated += 1

        await _update_job(db, state.get("job_id"), step=8, progress=80, message=message)
        await db.commit()

    return {
        "storyboard_count": generated,
        "expected_storyboard_count": len(key_shots),
        **_progress(state, 8, 80, message),
    }


async def continuity_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 9/10 - Auditing continuity and generating cost optimizations"
    project_id = state["project_id"]
    scenes = state.get("scenes", [])
    issues = ContinuityChecker.inspect(scenes)
    recommendations = ProductionPlanner.generate_optimizations(
        scenes, state.get("budget", {}).get("total_budget", 0.0)
    )

    async with AsyncSessionLocal() as db:
        await db.execute(delete(ContinuityIssue).where(ContinuityIssue.project_id == project_id))
        for issue in issues:
            db.add(
                ContinuityIssue(
                    project_id=project_id,
                    scene_from_id=issue.scene_from_id,
                    scene_to_id=issue.scene_to_id,
                    category=issue.category,
                    severity=issue.severity,
                    issue_text=issue.issue_text,
                    suggestion=issue.suggestion,
                    resolved=issue.resolved,
                )
            )

        await db.execute(
            delete(OptimizationRecommendation).where(OptimizationRecommendation.project_id == project_id)
        )
        for rec in recommendations:
            db.add(
                OptimizationRecommendation(
                    project_id=project_id,
                    category=rec.category,
                    current_plan=rec.current_plan,
                    suggested_plan=rec.suggested_plan,
                    potential_savings=rec.potential_savings,
                    reason=rec.reason,
                )
            )

        await _update_job(db, state.get("job_id"), step=9, progress=90, message=message)
        await db.commit()

    return {
        "continuity_issues": [i.model_dump() for i in issues],
        "recommendations": [r.model_dump() for r in recommendations],
        **_progress(state, 9, 90, message),
    }


def _compute_readiness(state: FilmProductionState) -> float:
    schedule = state.get("schedule", {})
    checks = [
        (len(state.get("scenes", [])) > 0, 15),
        (len(state.get("characters", [])) > 0, 10),
        (len(state.get("shots", [])) > 0, 20),
        (int(schedule.get("total_shooting_days", 0)) > 0, 10),
        (state.get("budget", {}).get("total_budget", 0) > 0, 15),
        (len(state.get("translations", {})) >= 2, 10),
        (state.get("storyboard_count", 0) > 0, 10),
        (bool(state.get("evaluation")), 10),
    ]
    return round(sum(weight for passed, weight in checks if passed), 1)


async def evaluate_node(state: FilmProductionState) -> Dict[str, Any]:
    message = "Step 10/10 - Running benchmark evaluation and computing readiness"
    evaluation = EvaluationEngine.run_benchmark_evaluation(
        predicted_scenes=state.get("scenes", []),
        predicted_characters=state.get("characters", []),
        predicted_budget_total=state.get("budget", {}).get("total_budget", 0.0),
        predicted_shots=state.get("shots", []),
        translated_text=state.get("translation_text", ""),
        screenplay_text=state.get("enhanced_screenplay", ""),
        predicted_storyboard_count=state.get("storyboard_count", 0),
        expected_storyboard_count=state.get("expected_storyboard_count", 0),
    )
    readiness = _compute_readiness({**state, "evaluation": evaluation})

    async with AsyncSessionLocal() as db:
        await db.execute(delete(EvaluationRun).where(EvaluationRun.project_id == state["project_id"]))
        db.add(
            EvaluationRun(
                project_id=state["project_id"],
                run_name=evaluation["run_name"],
                dataset_name=evaluation["dataset_name"],
                overall_score=evaluation["overall_score"],
                script_score=evaluation["script_score"],
                scene_score=evaluation["scene_score"],
                character_score=evaluation["character_score"],
                translation_score=evaluation["translation_score"],
                camera_score=evaluation["camera_score"],
                budget_score=evaluation["budget_score"],
                storyboard_score=evaluation["storyboard_score"],
                target_achieved=evaluation["target_achieved"],
                metrics_detail=evaluation["metrics_detail"],
                module_weaknesses=evaluation["module_weaknesses"],
            )
        )

        project = (
            await db.execute(select(Project).where(Project.id == state["project_id"]))
        ).scalar_one_or_none()
        if project:
            project.production_readiness = readiness
            project.ai_quality_score = evaluation["overall_score"]
            project.status = "ready" if readiness >= 80 else "processing"

        await _update_job(db, state.get("job_id"), step=10, progress=95, message=message)
        await db.commit()

    return {
        "evaluation": evaluation,
        "readiness": readiness,
        "quality_score": evaluation["overall_score"],
        **_progress(state, 10, 95, message),
    }


async def finalize_node(state: FilmProductionState) -> Dict[str, Any]:
    schedule = state.get("schedule", {})
    evaluation = state.get("evaluation", {})
    result_payload = {
        "project_id": state["project_id"],
        "status": "ready" if state.get("readiness", 0) >= 80 else "processing",
        "production_readiness": state.get("readiness", 0.0),
        "ai_quality_score": state.get("quality_score", 0.0),
        "scenes_count": len(state.get("scenes", [])),
        "shots_count": len(state.get("shots", [])),
        "characters_count": len(state.get("characters", [])),
        "storyboard_frames": state.get("storyboard_count", 0),
        "translations": sorted(state.get("translations", {}).keys()),
        "total_budget": state.get("budget", {}).get("total_budget", 0.0),
        "shooting_days": schedule.get("total_shooting_days", 0),
        "continuity_issues": len(state.get("continuity_issues", [])),
        "target_achieved": evaluation.get("target_achieved", False),
        "ai": state.get("ai_metadata", []),
    }
    message = "Production package complete"

    async with AsyncSessionLocal() as db:
        await _update_job(
            db,
            state.get("job_id"),
            step=TOTAL_STEPS,
            progress=100,
            message=message,
            status="completed",
            result_payload=result_payload,
        )

    return {
        "result_payload": result_payload,
        "status": "completed",
        "current_step": TOTAL_STEPS,
        "progress": 100,
        "message": message,
    }


# ---------------------------------------------------------------------------
# Graph wiring
# ---------------------------------------------------------------------------


def _route(state: FilmProductionState) -> str:
    return "failed" if state.get("error") else "continue"


_RETRYABLE = (OperationalError, DBAPIError, TimeoutError, ConnectionError, OSError)


def _guarded(node_name: str, fn):
    async def wrapper(state: FilmProductionState) -> Dict[str, Any]:
        try:
            return await fn(state)
        except _RETRYABLE:
            # Let LangGraph's RetryPolicy handle transient DB/network failures.
            raise
        except Exception as exc:
            logger.exception("Production graph node %s failed", node_name)
            message = f"Pipeline failed at {node_name}: {exc}"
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
            except Exception:  # never mask the original failure
                logger.exception("Could not persist failure for job %s", state.get("job_id"))
            return {
                "error": str(exc),
                "status": "failed",
                "message": message,
            }

    return wrapper


def build_production_graph():
    builder = StateGraph(FilmProductionState)
    retry = RetryPolicy(max_attempts=2, retry_on=_RETRYABLE)

    nodes = {
        "load": load_node,
        "analyze": analyze_node,
        "enhance": enhance_node,
        "breakdown": breakdown_node,
        "camera": camera_node,
        "schedule": schedule_node,
        "budget": budget_node,
        "translate": translate_node,
        "storyboard": storyboard_node,
        "continuity": continuity_node,
        "evaluate": evaluate_node,
        "finalize": finalize_node,
    }
    for name, fn in nodes.items():
        builder.add_node(name, _guarded(name, fn), retry_policy=retry)

    builder.add_edge(START, "load")
    order = [
        "load",
        "analyze",
        "enhance",
        "breakdown",
        "camera",
        "schedule",
        "budget",
        "translate",
        "storyboard",
        "continuity",
        "evaluate",
        "finalize",
    ]
    for current_node, next_node in zip(order, order[1:]):
        builder.add_conditional_edges(
            current_node,
            _route,
            {"continue": next_node, "failed": END},
        )
    builder.add_edge("finalize", END)
    return builder


async def run_production_graph(project_id: str, job_id: Optional[str] = None) -> Dict[str, Any]:
    """Execute the graph with SQLite checkpointing and persist terminal failures."""
    initial_state: FilmProductionState = {
        "project_id": project_id,
        "job_id": job_id or "",
        "current_step": 0,
        "progress": 0,
        "message": "Initializing production pipeline",
        "status": "processing",
        "ai_metadata": [],
    }
    config = {"configurable": {"thread_id": job_id or project_id}}

    try:
        async with AsyncSqliteSaver.from_conn_string(checkpoint_db_path()) as saver:
            graph = build_production_graph().compile(checkpointer=saver)
            final_state = await graph.ainvoke(initial_state, config)
    except Exception as exc:
        logger.exception("Production graph crashed for project %s", project_id)
        if job_id:
            try:
                async with AsyncSessionLocal() as db:
                    await _update_job(
                        db,
                        job_id,
                        step=0,
                        progress=0,
                        message=f"Pipeline crashed: {exc}",
                        status="failed",
                        error=str(exc),
                    )
            except Exception:
                logger.exception("Could not persist crash for job %s", job_id)
        raise

    if final_state.get("status") == "failed" and job_id:
        # The guarded node already recorded the failure; keep the message honest.
        logger.error("Production graph failed for project %s: %s", project_id, final_state.get("error"))

    return final_state
