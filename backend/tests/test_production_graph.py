import os
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_production_pack_is_orchestrated_by_langgraph(client):
    created = client.post(
        "/api/projects",
        json={
            "title": "Graph Verification Film",
            "genre": "Drama",
            "primary_language": "en",
            "additional_languages": ["hi", "mr"],
            "target_duration": 10,
        },
    )
    assert created.status_code == 201
    pid = created.json()["id"]

    script = client.post(
        f"/api/projects/{pid}/scripts",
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
    assert script.status_code == 201

    # A pack cannot be built before the required artifacts exist.
    blocked = client.post(f"/api/projects/{pid}/production-pack")
    assert blocked.status_code == 400
    assert "Missing" in blocked.json()["detail"]

    assert client.post(f"/api/projects/{pid}/breakdown").status_code == 200
    assert client.post(f"/api/projects/{pid}/budget", json={}).status_code == 200

    triggered = client.post(f"/api/projects/{pid}/production-pack")
    assert triggered.status_code == 200
    job = triggered.json()
    job_id = job["job_id"]

    status = client.get(f"/api/jobs/{job_id}")
    assert status.status_code == 200
    payload = status.json()
    assert payload["status"] == "completed", payload.get("error_message")
    assert payload["current_step"] == 3
    assert payload["progress_percentage"] == 100
    assert payload["result_payload"], "result_payload was never persisted"

    result = payload["result_payload"]
    assert result["project_id"] == pid
    assert result["scenes_count"] > 0
    assert result["budget_total"] > 0
    assert result["status"] == "ready"
    assert result["readiness_steps"], "readiness details missing"
    assert result["package_persisted"] is True
    package = result["package"]
    assert package["screenplay"].strip()
    assert len(package["scenes"]) == result["scenes_count"]
    assert package["budget"]["total_budget"] == result["budget_total"]

    dashboard = client.get(f"/api/projects/{pid}/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["production_readiness"] == 100.0

    # The workflow state is checkpointed to disk by AsyncSqliteSaver.
    assert Path(os.environ["LANGGRAPH_CHECKPOINT_DB"]).exists()
