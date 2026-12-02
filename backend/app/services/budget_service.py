"""Budget helpers: deterministic arithmetic and clearly separated AI advice."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Budget, BudgetItem, Character, Location, Project, Scene
from app.schemas import BudgetSuggestion, BudgetSuggestionList
from app.services.ai.errors import LLMError
from app.services.ai.factory import get_llm_provider
from app.services.budget_engine import BudgetEngine


class BudgetSuggestionError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


async def get_latest_budget(db: AsyncSession, project_id: str) -> Optional[Budget]:
    return (
        await db.execute(
            select(Budget)
            .where(Budget.project_id == project_id)
            .order_by(desc(Budget.created_at))
        )
    ).scalars().first()


async def get_budget_items(db: AsyncSession, budget: Budget) -> List[BudgetItem]:
    return list(
        (
            await db.execute(
                select(BudgetItem)
                .where(BudgetItem.budget_id == budget.id)
                .order_by(BudgetItem.category, BudgetItem.item_name)
            )
        ).scalars().all()
    )


def recalculate_totals(budget: Budget, items: List[BudgetItem]) -> None:
    """Single source of truth for every persisted budget total (INR)."""
    subtotal = sum((item.total_cost or 0.0) for item in items)
    contingency = subtotal * ((budget.contingency_percentage or 0.0) / 100.0)
    budget.subtotal = round(subtotal, 2)
    budget.contingency_amount = round(contingency, 2)
    budget.total_budget = round(subtotal + contingency, 2)
    budget.low_budget = round(budget.total_budget * 0.78, 2)
    budget.high_budget = round(budget.total_budget * 1.35, 2)


async def derive_counts(db: AsyncSession, project_id: str) -> Dict[str, int]:
    scene_count = (
        await db.execute(select(func.count(Scene.id)).where(Scene.project_id == project_id))
    ).scalar() or 0
    lead_count = (
        await db.execute(
            select(func.count(Character.id)).where(
                Character.project_id == project_id, Character.role_type == "Lead"
            )
        )
    ).scalar() or 0
    supporting_count = (
        await db.execute(
            select(func.count(Character.id)).where(
                Character.project_id == project_id, Character.role_type != "Lead"
            )
        )
    ).scalar() or 0
    location_count = (
        await db.execute(
            select(func.count(Location.id)).where(Location.project_id == project_id)
        )
    ).scalar() or 0

    if location_count == 0:
        distinct_locations = (
            await db.execute(
                select(func.count(func.distinct(Scene.location_name))).where(
                    Scene.project_id == project_id
                )
            )
        ).scalar() or 0
        location_count = distinct_locations

    return {
        "shooting_days": max(1, (scene_count + 2) // 3) if scene_count else 4,
        "lead_actors_count": max(1, lead_count),
        "supporting_actors_count": supporting_count,
        "locations_count": max(1, location_count),
        "crew_headcount": 14,
    }


async def build_ai_suggestions(
    project: Project, budget: Budget, items: List[BudgetItem]
) -> Dict[str, Any]:
    llm = get_llm_provider()
    if llm.provider_name == "demo":
        # Explicit rule-based demo output — never presented as a live model answer.
        top_categories = sorted(
            {(item.category, round(item.total_cost or 0.0, 2)) for item in items},
            key=lambda row: row[1],
            reverse=True,
        )[:3]
        suggestions = [
            BudgetSuggestion(
                title=f"Review {category} costs",
                detail=(
                    f"{category} is one of the largest confirmed lines at ₹{amount:,.0f}. "
                    "Negotiate package rates or reduce rental days before locking the budget."
                ),
                estimated_savings=f"Up to ₹{amount * 0.1:,.0f}",
            )
            for category, amount in top_categories
        ]
        return {
            "suggestions": suggestions,
            "model_used": llm.model_name,
            "provider": llm.provider_name,
            "demo_mode": True,
        }

    item_lines = "\n".join(
        f"- {item.category}: {item.item_name} — ₹{item.total_cost:,.0f}"
        for item in items
    )
    prompt = f"""You are a line producer reviewing a confirmed film budget.
Suggest realistic, non-destructive cost reductions. Never change the arithmetic.

PROJECT: {project.title}
GENRE: {project.genre}
CONFIRMED SUBTOTAL: ₹{budget.subtotal:,.2f}
CONTINGENCY: ₹{budget.contingency_amount:,.2f}
TOTAL: ₹{budget.total_budget:,.2f}

CONFIRMED LINE ITEMS:
{item_lines}

Return 3-5 suggestions. Each suggestion must have a short title, a concrete detail,
and an optional estimated_savings string in INR.
"""
    try:
        raw = await llm.generate_structured(
            prompt,
            system_prompt=(
                "You are a pragmatic film line producer. Return only structured JSON. "
                "Do not invent new totals; suggestions are advisory only."
            ),
            schema_name="BudgetSuggestionList",
            schema=BudgetSuggestionList,
        )
        parsed = BudgetSuggestionList.model_validate(raw)
    except LLMError as err:
        raise BudgetSuggestionError(
            f"AI budget suggestions failed ({err.category}). No suggestions were invented."
        ) from err
    except Exception as err:
        raise BudgetSuggestionError(
            "The model returned suggestions that did not match the required schema."
        ) from err

    return {
        "suggestions": parsed.suggestions,
        "model_used": llm.model_name,
        "provider": llm.provider_name,
        "demo_mode": False,
    }


def calculate(
    shooting_days: int,
    lead_actors_count: int,
    supporting_actors_count: int,
    locations_count: int,
    crew_headcount: int,
    contingency_percentage: float,
) -> Dict[str, Any]:
    return BudgetEngine.calculate_budget(
        shooting_days=shooting_days,
        lead_actors_count=lead_actors_count,
        supporting_actors_count=supporting_actors_count,
        locations_count=locations_count,
        crew_headcount=crew_headcount,
        contingency_percentage=contingency_percentage,
    )
