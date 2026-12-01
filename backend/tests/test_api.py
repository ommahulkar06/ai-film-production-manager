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
        "content": "INT. DETECTIVE OFFICE - NIGHT\nRain drums against blinds. Inspector Kabir checks a file.",
        "source_type": "text"
    }
    script_res = client.post(f"/api/projects/{proj_id}/scripts", json=script_payload)
    assert script_res.status_code == 201
    assert script_res.json()["detected_language"] == "en"

    # 4. Trigger script enhancement
    enh_res = client.post(f"/api/projects/{proj_id}/enhance", json={"instructions": "Format in master-scene format"})
    assert enh_res.status_code == 200
    assert enh_res.json()["enhanced_content"] is not None

    # 5. Trigger full production pack
    pipe_res = client.post(f"/api/projects/{proj_id}/production-pack")
    assert pipe_res.status_code == 200
    job_data = pipe_res.json()
    assert "job_id" in job_data
    assert job_data["status"] in ["processing", "completed"]

    # 6. Fetch project dashboard
    dash_res = client.get(f"/api/projects/{proj_id}/dashboard")
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    assert dash_data["title"] == "Neon Monsoon"
    assert "estimated_budget" in dash_data
    assert "ai_quality_score" in dash_data
