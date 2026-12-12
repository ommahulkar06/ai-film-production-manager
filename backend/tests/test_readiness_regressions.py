"""Regression coverage for breakdown guards, budget math, and pack readiness."""

import pytest
from starlette.testclient import TestClient

from app.main import app
from app.services.ai.base import LLMStructuredResult


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _create_project(client, title: str) -> str:
    res = client.post(
        "/api/projects",
        json={
            "title": title,
            "genre": "Drama",
            "primary_language": "en",
            "additional_languages": ["hi", "mr"],
            "target_duration": 10,
        },
    )
    assert res.status_code == 201
    return res.json()["id"]


def _add_script(client, project_id: str) -> None:
    res = client.post(
        f"/api/projects/{project_id}/scripts",
        json={
            "content": (
                "SCENE 1: INT. STUDIO - NIGHT\n"
                "Rain taps the glass. RAVI opens a sealed letter.\n"
                "SCENE 2: EXT. STREET - NIGHT\n"
                "A stranger waits under a streetlamp.\n"
            ),
            "source_type": "text",
        },
    )
    assert res.status_code == 201


class _EmptySceneProvider:
    """A live-shaped provider that violates the non-empty scene contract."""

    model_name = "gemini-3.8-flash"
    provider_name = "gemini"

    async def generate_structured_result(self, *args, **kwargs):
        return LLMStructuredResult(
            data={
                "project": {
                    "title": "Empty",
                    "genre": "Drama",
                    "language": "en",
                    "runtime_minutes": 10,
                },
                "characters": [],
                "locations": [],
                "scenes": [],
            },
            model=self.model_name,
            provider=self.provider_name,
        )


def test_empty_scene_response_is_rejected_and_previous_scenes_survive(client, monkeypatch):
    project_id = _create_project(client, "Empty Scene Guard")
    _add_script(client, project_id)

    first = client.post(f"/api/projects/{project_id}/breakdown")
    assert first.status_code == 200
    previous_count = first.json()["scene_count"]
    assert previous_count > 0

    monkeypatch.setattr(
        "app.services.llm_analyzer.get_llm_provider", lambda: _EmptySceneProvider()
    )
    failed = client.post(f"/api/projects/{project_id}/breakdown")

    assert failed.status_code == 502
    assert "no scenes" in failed.json()["detail"].lower()

    persisted = client.get(f"/api/projects/{project_id}/scenes")
    assert persisted.status_code == 200
    assert len(persisted.json()) == previous_count


def test_pack_readiness_names_missing_budget_and_links_to_budget(client):
    project_id = _create_project(client, "Readiness Messaging")
    _add_script(client, project_id)
    assert client.post(f"/api/projects/{project_id}/breakdown").status_code == 200

    readiness = client.get(f"/api/projects/{project_id}/production-pack/readiness")
    assert readiness.status_code == 200
    data = readiness.json()

    assert data["ready"] is False
    assert "Budget saved" in data["missing"]
    steps = {step["key"]: step for step in data["steps"]}
    assert steps["breakdown"]["complete"] is True
    assert steps["budget"]["complete"] is False
    assert steps["budget"]["action_tab"] == "budget"
    assert steps["budget_math"]["action_tab"] == "budget"

    refused = client.post(f"/api/projects/{project_id}/production-pack")
    assert refused.status_code == 400
    assert "Budget saved" in refused.json()["detail"]


def test_budget_items_recompute_decimal_totals_after_add_and_delete(client):
    project_id = _create_project(client, "Decimal Budget")
    calculated = client.post(
        f"/api/projects/{project_id}/budget", json={"contingency_percentage": 10}
    )
    assert calculated.status_code == 200
    base = calculated.json()

    added = client.post(
        f"/api/projects/{project_id}/budget/items",
        json={
            "category": "Custom",
            "item_name": "Fractional prop",
            "quantity": 0.1,
            "unit": "fixed",
            "unit_rate": 0.333,
        },
    )
    assert added.status_code == 201
    with_extra = added.json()
    custom = next(
        item for item in with_extra["items"] if item["item_name"] == "Fractional prop"
    )
    assert custom["total_cost"] == 0.03

    subtotal = round(sum(item["total_cost"] for item in with_extra["items"]), 2)
    contingency = round(subtotal * with_extra["contingency_percentage"] / 100, 2)
    total = round(subtotal + contingency, 2)
    assert with_extra["subtotal"] == subtotal
    assert with_extra["contingency_amount"] == contingency
    assert with_extra["total_budget"] == total
    assert with_extra["low_budget"] == round(total * 0.78, 2)
    assert with_extra["high_budget"] == round(total * 1.35, 2)

    deleted = client.delete(
        f"/api/projects/{project_id}/budget/items/{custom['id']}"
    )
    assert deleted.status_code == 200
    restored = deleted.json()
    assert restored["subtotal"] == base["subtotal"]
    assert restored["total_budget"] == base["total_budget"]
    assert restored["low_budget"] == base["low_budget"]
    assert restored["high_budget"] == base["high_budget"]
    assert all(item["item_name"] != "Fractional prop" for item in restored["items"])

    readiness = client.get(f"/api/projects/{project_id}/production-pack/readiness")
    steps = {step["key"]: step for step in readiness.json()["steps"]}
    assert steps["budget"]["complete"] is True
    assert steps["budget_math"]["complete"] is True
