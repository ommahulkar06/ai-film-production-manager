import pytest
from app.services.budget_engine import BudgetEngine


def test_budget_calculation_math():
    """Verify deterministic arithmetic in budget calculations."""
    result = BudgetEngine.calculate_budget(
        shooting_days=4,
        lead_actors_count=2,
        supporting_actors_count=1,
        locations_count=2,
        crew_headcount=12,
        contingency_percentage=10.0
    )

    assert result["currency"] == "INR"
    assert result["currency_symbol"] == "₹"
    assert result["subtotal"] > 0
    assert result["contingency_amount"] == round(result["subtotal"] * 0.10, 2)
    assert result["total_budget"] == round(result["subtotal"] + result["contingency_amount"], 2)
    assert result["low_budget"] < result["total_budget"]
    assert result["high_budget"] > result["total_budget"]

    # Verify line items contain required categories
    categories = {item["category"] for item in result["items"]}
    assert "Actors" in categories
    assert "Crew" in categories
    assert "Camera" in categories
    assert "Lighting" in categories
    assert "Location" in categories
    assert "Post-production" in categories


def test_budget_single_day_positive():
    result = BudgetEngine.calculate_budget(
        shooting_days=1,
        lead_actors_count=1,
        supporting_actors_count=0,
        locations_count=1
    )
    assert result["total_budget"] > 50000.0
    assert len(result["assumptions"]) > 0
