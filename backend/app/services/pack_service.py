"""Final Production Pack readiness and export assembly.

Every value returned here is read from persisted project data. Nothing is
generated or invented by this module.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Budget, BudgetItem, Project, Scene, Script
from app.services.ai.factory import get_llm_provider

TWOPLACES = Decimal("0.01")


class PackNotReadyError(Exception):
    def __init__(self, message: str, missing: List[str]) -> None:
        super().__init__(message)
        self.missing = missing


def _money(value: Any) -> Decimal:
    """Quantize any persisted numeric value to two decimal places."""
    try:
        return Decimal(str(value or 0)).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
    except Exception:
        return Decimal("0.00")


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
    budget_ok = bool(budget and _money(budget.total_budget) > 0 and len(items) > 0)

    expected_subtotal = sum((_money(item.total_cost) for item in items), Decimal("0.00"))
    expected_contingency = (
        expected_subtotal * _money(budget.contingency_percentage) / Decimal("100")
    ).quantize(TWOPLACES, rounding=ROUND_HALF_UP) if budget else Decimal("0.00")
    expected_total = (expected_subtotal + expected_contingency).quantize(
        TWOPLACES, rounding=ROUND_HALF_UP
    )
    expected_low = (expected_total * Decimal("0.78")).quantize(
        TWOPLACES, rounding=ROUND_HALF_UP
    )
    expected_high = (expected_total * Decimal("1.35")).quantize(
        TWOPLACES, rounding=ROUND_HALF_UP
    )

    math_checks: Dict[str, bool] = {}
    if budget and items:
        math_checks = {
            "subtotal": _money(budget.subtotal) == expected_subtotal,
            "contingency": _money(budget.contingency_amount) == expected_contingency,
            "total": _money(budget.total_budget) == expected_total,
            "low_budget": _money(budget.low_budget) == expected_low,
            "high_budget": _money(budget.high_budget) == expected_high,
        }
    failed_checks = [name for name, ok in math_checks.items() if not ok]
    math_ok = budget_ok and bool(math_checks) and not failed_checks

    if math_ok:
        math_detail = "Subtotal, contingency, total, and low/high variance reconcile."
    elif not budget_ok:
        math_detail = "Save a budget with line items before arithmetic can be verified."
    else:
        math_detail = (
            "Budget totals do not reconcile ("
            + ", ".join(failed_checks)
            + "). Recalculate the budget."
        )

    steps = [
        {
            "key": "screenplay",
            "label": "Screenplay saved",
            "complete": screenplay_ok,
            "detail": "A screenplay is stored for this project."
            if screenplay_ok
            else "Add or paste a screenplay first.",
            "action_tab": None if screenplay_ok else "breakdown",
        },
        {
            "key": "breakdown",
            "label": "Screen breakdown saved",
            "complete": scenes_ok,
            "detail": f"{len(scenes)} scene(s) persisted."
            if scenes_ok
            else "Run Screen Breakdown to persist at least one scene.",
            "action_tab": None if scenes_ok else "breakdown",
        },
        {
            "key": "budget",
            "label": "Budget saved",
            "complete": budget_ok,
            "detail": f"₹{budget.total_budget:,.2f} confirmed with {len(items)} line item(s)."
            if budget_ok
            else "Calculate and save a budget with line items first.",
            "action_tab": None if budget_ok else "budget",
        },
        {
            "key": "budget_math",
            "label": "Budget arithmetic verified",
            "complete": math_ok,
            "detail": math_detail,
            "action_tab": None if math_ok else "budget",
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
    # Provenance is informational only. The pack must assemble from persisted
    # data even when the AI provider is misconfigured.
    try:
        llm = get_llm_provider()
        model_used = llm.model_name
        provider_name = llm.provider_name
    except Exception:
        model_used = settings.LLM_MODEL or "unconfigured"
        provider_name = settings.LLM_PROVIDER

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
        "model_used": model_used,
        "demo_mode": settings.DEMO_MODE or provider_name == "demo",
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
