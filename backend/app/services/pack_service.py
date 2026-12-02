"""Final Production Pack readiness and export assembly.

Every value returned here is read from persisted project data. Nothing is
generated or invented by this module.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Budget, BudgetItem, Project, Scene, Script
from app.services.ai.factory import get_llm_provider


class PackNotReadyError(Exception):
    def __init__(self, message: str, missing: List[str]) -> None:
        super().__init__(message)
        self.missing = missing


async def compute_readiness(db: AsyncSession, project_id: str) -> Dict[str, Any]:
    project = (
        await db.execute(select(Project).where(Project.id == project_id))
    ).scalar_one_or_none()
    if not project:
        raise PackNotReadyError("Project not found", ["Project record"])

    script = (
        await db.execute(
            select(Script)
            .where(Script.project_id == project_id)
            .order_by(desc(Script.created_at))
        )
    ).scalars().first()
    scenes = (
        await db.execute(
            select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number)
        )
    ).scalars().all()
    budget = (
        await db.execute(
            select(Budget)
            .where(Budget.project_id == project_id)
            .order_by(desc(Budget.created_at))
        )
    ).scalars().first()
    items = []
    if budget:
        items = (
            await db.execute(select(BudgetItem).where(BudgetItem.budget_id == budget.id))
        ).scalars().all()

    screenplay_ok = bool(script and (script.raw_content or "").strip())
    scenes_ok = len(scenes) > 0
    budget_ok = bool(budget and (budget.total_budget or 0) > 0 and len(items) > 0)
    math_ok = False
    if budget and items:
        expected_subtotal = round(sum((item.total_cost or 0.0) for item in items), 2)
        expected_contingency = round(
            expected_subtotal * ((budget.contingency_percentage or 0.0) / 100.0), 2
        )
        math_ok = (
            abs(expected_subtotal - round(budget.subtotal or 0.0, 2)) < 0.01
            and abs(expected_contingency - round(budget.contingency_amount or 0.0, 2)) < 0.01
            and abs(
                round(expected_subtotal + expected_contingency, 2)
                - round(budget.total_budget or 0.0, 2)
            )
            < 0.01
        )

    steps = [
        {
            "key": "screenplay",
            "label": "Screenplay saved",
            "complete": screenplay_ok,
            "detail": "A screenplay is stored for this project."
            if screenplay_ok
            else "Add or paste a screenplay first.",
        },
        {
            "key": "breakdown",
            "label": "Screen breakdown saved",
            "complete": scenes_ok,
            "detail": f"{len(scenes)} scene(s) persisted."
            if scenes_ok
            else "Run Screen Breakdown to persist scenes.",
        },
        {
            "key": "budget",
            "label": "Budget saved",
            "complete": budget_ok,
            "detail": f"₹{budget.total_budget:,.0f} confirmed."
            if budget_ok
            else "Calculate and save a budget first.",
        },
        {
            "key": "budget_math",
            "label": "Budget arithmetic verified",
            "complete": math_ok,
            "detail": "Subtotal, contingency, and total reconcile."
            if math_ok
            else "Budget totals do not reconcile; recalculate the budget.",
        },
    ]
    missing = [step["label"] for step in steps if not step["complete"]]
    return {
        "project": project,
        "script": script,
        "scenes": scenes,
        "budget": budget,
        "items": items,
        "steps": steps,
        "ready": len(missing) == 0,
        "missing": missing,
    }


def _iso(value) -> str:
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc).isoformat()
    return datetime.now(timezone.utc).isoformat()


async def assemble_pack_data(db: AsyncSession, project_id: str) -> Dict[str, Any]:
    readiness = await compute_readiness(db, project_id)
    project: Project = readiness["project"]
    script: Script | None = readiness["script"]
    scenes: List[Scene] = readiness["scenes"]
    budget: Budget | None = readiness["budget"]
    items: List[BudgetItem] = readiness["items"]
    llm = get_llm_provider()

    return {
        "title": project.title,
        "genre": project.genre,
        "production_type": project.production_type,
        "production_scale": project.production_scale,
        "country_region": project.country_region,
        "target_duration": project.target_duration,
        "status": project.status,
        "production_readiness": project.production_readiness,
        "generated_at": _iso(datetime.now(timezone.utc)),
        "model_used": llm.model_name,
        "demo_mode": settings.DEMO_MODE or llm.provider_name == "demo",
        "screenplay": (script.raw_content if script else "") or "",
        "scenes": [
            {
                "scene_id": scene.scene_id,
                "scene_number": scene.scene_number,
                "heading": scene.heading,
                "int_ext": scene.int_ext,
                "location": scene.location_name,
                "time": scene.time_of_day,
                "duration_estimate": scene.duration_estimate,
                "action_description": scene.action_description,
                "dialogue_summary": scene.dialogue_summary,
                "characters": scene.characters or [],
                "extras": scene.extras or [],
                "props": scene.props or [],
                "wardrobe": scene.wardrobe or [],
                "vehicles": scene.vehicles or [],
                "lighting_needs": scene.lighting_needs,
                "sound_needs": scene.sound_needs,
                "vfx": scene.vfx,
                "sfx": scene.sfx,
                "makeup": scene.makeup,
                "difficulty": scene.difficulty,
                "special_equipment": scene.special_equipment,
                "weather": scene.weather,
                "continuity_requirements": scene.continuity_requirements,
            }
            for scene in scenes
        ],
        "budget": {
            "currency": budget.currency if budget else "INR",
            "currency_symbol": budget.currency_symbol if budget else "₹",
            "subtotal": budget.subtotal if budget else 0.0,
            "contingency_percentage": budget.contingency_percentage if budget else 0.0,
            "contingency_amount": budget.contingency_amount if budget else 0.0,
            "total_budget": budget.total_budget if budget else 0.0,
            "low_budget": budget.low_budget if budget else 0.0,
            "high_budget": budget.high_budget if budget else 0.0,
            "assumptions": (budget.assumptions if budget else []) or [],
            "items": [
                {
                    "category": item.category,
                    "item_name": item.item_name,
                    "quantity": item.quantity,
                    "unit": item.unit,
                    "unit_rate": item.unit_rate,
                    "total_cost": item.total_cost,
                    "notes": item.notes,
                }
                for item in items
            ],
        },
        "readiness": {
            "ready": readiness["ready"],
            "steps": readiness["steps"],
            "missing": readiness["missing"],
        },
    }
