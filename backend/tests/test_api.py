import pytest
from starlette.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_check_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert data["demo_mode"] is True


def test_projects_crud_workflow(client):
    # 1. Create project
    create_payload = {
        "title": "Neon Monsoon",
        "genre": "Neo-Noir Crime Thriller",
        "primary_language": "en",
        "additional_languages": ["hi", "mr"],
        "target_duration": 20,
        "estimated_runtime": 20,
        "production_type": "Short Film",
        "budget_range": "₹3,00,000 - ₹5,00,000",
        "country_region": "India (Mumbai)",
        "production_scale": "Indie",
        "target_audience": "Film Festivals"
    }
    create_res = client.post("/api/projects", json=create_payload)
    assert create_res.status_code == 201
    proj_data = create_res.json()
    proj_id = proj_data["id"]
    assert proj_data["title"] == "Neon Monsoon"

    # 2. Get project by ID
    get_res = client.get(f"/api/projects/{proj_id}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Neon Monsoon"

    # 3. Add script text
    script_payload = {
        "content": (
            "INT. DETECTIVE OFFICE - NIGHT\n"
            "Rain drums against blinds. Inspector Kabir checks a file.\n\n"
            "EXT. STREET - NIGHT\n"
            "A figure waits under the streetlamp.\n"
        ),
        "source_type": "text"
    }
    script_res = client.post(f"/api/projects/{proj_id}/scripts", json=script_payload)
    assert script_res.status_code == 201
    assert script_res.json()["detected_language"] == "en"

    # 4. Run the screen breakdown (demo provider derives scenes from the script).
    breakdown_res = client.post(f"/api/projects/{proj_id}/breakdown")
    assert breakdown_res.status_code == 200
    breakdown = breakdown_res.json()
    assert breakdown["scene_count"] > 0
    assert breakdown["demo_mode"] is True
    assert len(breakdown["scenes"]) == breakdown["scene_count"]

    scene_id = breakdown["scenes"][0]["id"]
    edit_res = client.put(
        f"/api/projects/{proj_id}/scenes/{scene_id}",
        json={"difficulty": "High", "lighting_needs": "Single practical source"},
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["difficulty"] == "High"

    # 5. Calculate the deterministic budget.
    budget_res = client.post(
        f"/api/projects/{proj_id}/budget", json={"contingency_percentage": 10}
    )
    assert budget_res.status_code == 200
    budget = budget_res.json()
    assert budget["currency"] == "INR"
    assert budget["total_budget"] == round(
        budget["subtotal"] + budget["contingency_amount"], 2
    )
    assert len(budget["items"]) > 0

    custom = client.post(
        f"/api/projects/{proj_id}/budget/items",
        json={
            "category": "Custom",
            "item_name": "Rain machine rental",
            "quantity": 2,
            "unit": "days",
            "unit_rate": 5000,
        },
    )
    assert custom.status_code == 201
    custom_budget = custom.json()
    assert custom_budget["total_budget"] > budget["total_budget"]

    # 6. Readiness is computed from saved artifacts.
    readiness = client.get(f"/api/projects/{proj_id}/production-pack/readiness")
    assert readiness.status_code == 200
    assert readiness.json()["ready"] is True

    # 7. Trigger the Final Production Pack.
    pack_res = client.post(f"/api/projects/{proj_id}/production-pack")
    assert pack_res.status_code == 200
    job_data = pack_res.json()
    assert "job_id" in job_data
    assert job_data["status"] in ["processing", "completed"]

    job = client.get(f"/api/jobs/{job_data['job_id']}")
    assert job.status_code == 200
    assert job.json()["status"] == "completed"
    assert job.json()["result_payload"]["status"] == "ready"

    # 8. Project dashboard is data-driven.
    dash_res = client.get(f"/api/projects/{proj_id}/dashboard")
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    assert dash_data["title"] == "Neon Monsoon"
    assert dash_data["scene_count"] == breakdown["scene_count"]
    assert dash_data["estimated_budget"] == custom_budget["total_budget"]
    assert dash_data["script_present"] is True
    assert dash_data["scenes_present"] is True
    assert dash_data["budget_present"] is True

    # 9. Export JSON and PDF from saved data.
    export_json = client.get(f"/api/projects/{proj_id}/export/json")
    assert export_json.status_code == 200
    payload = export_json.json()
    assert payload["readiness"]["ready"] is True
    assert payload["budget"]["total_budget"] == custom_budget["total_budget"]

    export_pdf = client.get(f"/api/projects/{proj_id}/export/pdf")
    assert export_pdf.status_code == 200
    assert export_pdf.content.startswith(b"%PDF")

    # 10. Delete removes the project.
    delete_res = client.delete(f"/api/projects/{proj_id}")
    assert delete_res.status_code == 204
    assert client.get(f"/api/projects/{proj_id}").status_code == 404


def test_removed_feature_routes_are_not_mounted(client):
    for path in (
        "/api/projects/anything/enhance",
        "/api/projects/anything/storyboard",
        "/api/projects/anything/continuity-check",
        "/api/projects/anything/evaluation",
        "/api/projects/anything/translations",
        "/api/projects/anything/camera-plan",
    ):
        assert client.get(path).status_code == 404, path


def test_global_dashboard_is_data_driven(client):
    res = client.get("/api/dashboard")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data["total_projects"], int)
    assert isinstance(data["total_scenes"], int)
    assert isinstance(data["recent_projects"], list)
