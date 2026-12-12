import json

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Budget, BudgetItem, Project
from app.schemas import (
    BudgetCalculateRequest,
    BudgetItemCreate,
    BudgetItemSchema,
    BudgetResponse,
    BudgetSuggestionsResponse,
)
from app.services.budget_service import (
    BudgetSuggestionError,
    build_ai_suggestions,
    calculate,
    derive_counts,
    get_budget_items,
    get_latest_budget,
    line_total,
    recalculate_totals,
)

router = APIRouter()


def _budget_response(budget: Budget, items) -> BudgetResponse:
    return BudgetResponse(
        id=budget.id,
        project_id=budget.project_id,
        currency=budget.currency,
        currency_symbol=budget.currency_symbol,
        subtotal=budget.subtotal,
        contingency_percentage=budget.contingency_percentage,
        contingency_amount=budget.contingency_amount,
        total_budget=budget.total_budget,
        low_budget=budget.low_budget,
        high_budget=budget.high_budget,
        assumptions=budget.assumptions or [],
        items=[BudgetItemSchema.model_validate(item) for item in items],
    )


async def _require_project(db: AsyncSession, project_id: str) -> Project:
    project = (
        await db.execute(select(Project).where(Project.id == project_id))
    ).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/{project_id}/budget", response_model=BudgetResponse)
async def get_budget(project_id: str, db: AsyncSession = Depends(get_db)):
    await _require_project(db, project_id)
    budget = await get_latest_budget(db, project_id)
    if not budget:
        raise HTTPException(status_code=404, detail="No budget calculated for project yet")
    items = await get_budget_items(db, budget)
    return _budget_response(budget, items)


@router.post("/{project_id}/budget", response_model=BudgetResponse)
async def calculate_budget(
    project_id: str,
    data: BudgetCalculateRequest,
    db: AsyncSession = Depends(get_db),
):
    await _require_project(db, project_id)
    derived = await derive_counts(db, project_id)

    shooting_days = data.shooting_days or derived["shooting_days"]
    lead_actors = data.lead_actors_count or derived["lead_actors_count"]
    supporting = (
        data.supporting_actors_count
        if data.supporting_actors_count is not None
        else derived["supporting_actors_count"]
    )
    locations = data.locations_count or derived["locations_count"]
    crew = data.crew_headcount or derived["crew_headcount"]

    result = calculate(
        shooting_days=shooting_days,
        lead_actors_count=lead_actors,
        supporting_actors_count=supporting,
        locations_count=locations,
        crew_headcount=crew,
        contingency_percentage=data.contingency_percentage,
    )

    # Recalculation replaces the previous plan. Confirmed custom expenses are
    # intentionally not carried over to a different rate card. Delete line items
    # explicitly so no orphan rows survive on any database backend.
    previous = (
        await db.execute(select(Budget).where(Budget.project_id == project_id))
    ).scalars().all()
    for old in previous:
        await db.execute(delete(BudgetItem).where(BudgetItem.budget_id == old.id))
        await db.delete(old)
    await db.flush()

    budget = Budget(
        project_id=project_id,
        currency=result["currency"],
        currency_symbol=result["currency_symbol"],
        subtotal=result["subtotal"],
        contingency_percentage=result["contingency_percentage"],
        contingency_amount=result["contingency_amount"],
        total_budget=result["total_budget"],
        low_budget=result["low_budget"],
        high_budget=result["high_budget"],
        assumptions=result["assumptions"],
    )
    db.add(budget)
    await db.flush()

    for item in result["items"]:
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

    await db.commit()
    await db.refresh(budget)
    items = await get_budget_items(db, budget)
    return _budget_response(budget, items)


@router.post("/{project_id}/budget/items", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
async def add_budget_item(
    project_id: str,
    data: BudgetItemCreate,
    db: AsyncSession = Depends(get_db),
):
    await _require_project(db, project_id)
    budget = await get_latest_budget(db, project_id)
    if not budget:
        raise HTTPException(
            status_code=400, detail="Calculate a budget before adding custom expenses."
        )

    item = BudgetItem(
        budget_id=budget.id,
        category=data.category,
        item_name=data.item_name,
        quantity=data.quantity,
        unit=data.unit,
        unit_rate=data.unit_rate,
        total_cost=line_total(data.quantity, data.unit_rate),
        notes=data.notes,
    )
    db.add(item)
    await db.flush()

    items = await get_budget_items(db, budget)
    recalculate_totals(budget, items)
    await db.commit()
    await db.refresh(budget)
    return _budget_response(budget, items)


@router.delete("/{project_id}/budget/items/{item_id}", response_model=BudgetResponse)
async def delete_budget_item(
    project_id: str,
    item_id: str,
    db: AsyncSession = Depends(get_db),
):
    await _require_project(db, project_id)
    budget = await get_latest_budget(db, project_id)
    if not budget:
        raise HTTPException(status_code=404, detail="No budget found for project")

    item = (
        await db.execute(
            select(BudgetItem).where(
                BudgetItem.id == item_id, BudgetItem.budget_id == budget.id
            )
        )
    ).scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Budget item not found")

    await db.delete(item)
    await db.flush()

    items = await get_budget_items(db, budget)
    recalculate_totals(budget, items)
    await db.commit()
    await db.refresh(budget)
    return _budget_response(budget, items)


@router.get("/{project_id}/budget/export/json")
async def export_budget_json(project_id: str, db: AsyncSession = Depends(get_db)):
    await _require_project(db, project_id)
    budget = await get_latest_budget(db, project_id)
    if not budget:
        raise HTTPException(status_code=404, detail="No budget calculated for project yet")
    items = await get_budget_items(db, budget)
    payload = _budget_response(budget, items).model_dump()
    filename = f"{project_id}_Budget.json"
    return Response(
        content=json.dumps(payload, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post("/{project_id}/budget/suggestions", response_model=BudgetSuggestionsResponse)
async def budget_suggestions(project_id: str, db: AsyncSession = Depends(get_db)):
    project = await _require_project(db, project_id)
    budget = await get_latest_budget(db, project_id)
    if not budget:
        raise HTTPException(
            status_code=400, detail="Calculate a budget before requesting suggestions."
        )
    items = await get_budget_items(db, budget)
    try:
        result = await build_ai_suggestions(project, budget, items)
    except BudgetSuggestionError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    return BudgetSuggestionsResponse(**result)
