import json

import pytest
from starlette.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def project_id(client):
    res = client.post(
        "/api/projects",
        json={
            "title": "Assistant Test Film",
            "genre": "Drama",
            "primary_language": "en",
            "additional_languages": ["hi", "mr"],
            "target_duration": 12,
        },
    )
    assert res.status_code == 201
    pid = res.json()["id"]
    script = client.post(
        f"/api/projects/{pid}/scripts",
        json={"content": "INT. ROOM - NIGHT\n\nRAVI\nWe should go.", "source_type": "text"},
    )
    assert script.status_code == 201
    return pid


def _create_conversation(client, project_id, title="Test conversation"):
    res = client.post(
        "/api/assistant/conversations",
        json={"title": title, "project_id": project_id},
    )
    assert res.status_code == 201
    return res.json()


def test_conversation_lifecycle(client, project_id):
    conversation = _create_conversation(client, project_id)
    cid = conversation["id"]
    assert conversation["project_id"] == project_id

    listing = client.get("/api/assistant/conversations")
    assert listing.status_code == 200
    assert any(item["id"] == cid for item in listing.json())

    renamed = client.patch(
        f"/api/assistant/conversations/{cid}", json={"title": "Renamed conversation"}
    )
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Renamed conversation"

    deleted = client.delete(f"/api/assistant/conversations/{cid}")
    assert deleted.status_code == 204

    missing = client.get(f"/api/assistant/conversations/{cid}")
    assert missing.status_code == 404


def test_send_message_persists_both_turns(client, project_id):
    cid = _create_conversation(client, project_id)["id"]

    res = client.post(
        f"/api/assistant/conversations/{cid}/messages",
        json={"content": "What is missing from this production package?", "project_id": project_id},
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["user_message"]["role"] == "user"
    assert payload["assistant_message"]["role"] == "assistant"
    assert payload["assistant_message"]["content"].strip()
    assert payload["assistant_message"]["provider"] == "demo"

    history = client.get(f"/api/assistant/conversations/{cid}")
    assert history.status_code == 200
    roles = [message["role"] for message in history.json()["messages"]]
    assert roles == ["user", "assistant"]

    regenerated = client.post(
        f"/api/assistant/conversations/{cid}/regenerate", json={"project_id": project_id}
    )
    assert regenerated.status_code == 200
    assert regenerated.json()["assistant_message"]["metadata_info"]["regenerated"] is True

    history = client.get(f"/api/assistant/conversations/{cid}")
    roles = [message["role"] for message in history.json()["messages"]]
    assert roles == ["user", "assistant"]


def test_streaming_message_emits_sse_and_persists(client, project_id):
    cid = _create_conversation(client, project_id)["id"]

    res = client.post(
        f"/api/assistant/conversations/{cid}/messages/stream",
        json={"content": "Give me three blocking ideas.", "project_id": project_id},
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/event-stream")

    events = [
        json.loads(line[len("data: "):])
        for line in res.text.splitlines()
        if line.startswith("data: ")
    ]
    assert any(event["type"] == "chunk" for event in events)
    done = [event for event in events if event["type"] == "done"]
    assert done, "stream did not emit a done event"
    assert done[-1]["message"]["content"].strip()

    history = client.get(f"/api/assistant/conversations/{cid}")
    assert len(history.json()["messages"]) == 2


def test_production_intent_requires_confirmation(client, project_id):
    cid = _create_conversation(client, project_id)["id"]

    res = client.post(
        f"/api/assistant/conversations/{cid}/messages",
        json={"content": "Please run the full pipeline for me.", "project_id": project_id},
    )
    assert res.status_code == 200
    assistant = res.json()["assistant_message"]
    assert assistant["metadata_info"]["requires_confirmation"] is True
    assert "confirm" in assistant["content"].lower()


def test_action_endpoint_requires_explicit_confirmation(client, project_id):
    res = client.post(
        "/api/assistant/actions/production-pack",
        json={"project_id": project_id, "confirm": False},
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["requires_confirmation"] is True
    assert payload["job"] is None


def test_action_endpoint_rejects_project_without_script(client):
    created = client.post(
        "/api/projects", json={"title": "No Script Project", "genre": "Drama"}
    )
    pid = created.json()["id"]
    res = client.post(
        "/api/assistant/actions/production-pack",
        json={"project_id": pid, "confirm": True},
    )
    assert res.status_code == 400
