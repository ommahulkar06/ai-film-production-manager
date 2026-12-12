import json

import pytest
from starlette.testclient import TestClient

from app.main import app
from app.services.ai.base import LLMStreamChunk, LLMTextResult
from app.services.ai.errors import LLMAuthenticationError


class _MockAssistantLLM:
    model_name = "gemini-3.8-flash"
    provider_name = "gemini"

    def __init__(self) -> None:
        self.text_calls = 0
        self.stream_calls = 0

    async def generate_text_result(self, *args, **kwargs):
        self.text_calls += 1
        return LLMTextResult(
            text="Mocked assistant answer.",
            model=self.model_name,
            provider=self.provider_name,
            used_fallback=False,
        )

    async def stream_text(self, *args, **kwargs):
        self.stream_calls += 1
        yield LLMStreamChunk(
            text="Mocked ",
            model=self.model_name,
            provider=self.provider_name,
        )
        yield LLMStreamChunk(
            text="stream.",
            model=self.model_name,
            provider=self.provider_name,
        )
        yield LLMStreamChunk(
            model=self.model_name,
            provider=self.provider_name,
            done=True,
        )


class _FailingAssistantLLM:
    model_name = "gemini-3.8-flash"
    provider_name = "gemini"

    async def generate_text_result(self, *args, **kwargs):
        raise LLMAuthenticationError(
            "Gemini rejected the API credentials. Check GEMINI_API_KEY.",
            status_code=401,
            provider_detail="401 API key not valid",
        )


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


def test_mocked_text_and_stream_paths_record_real_model(client, project_id, monkeypatch):
    fake = _MockAssistantLLM()
    monkeypatch.setattr("app.services.assistant_service.get_llm_provider", lambda: fake)
    cid = _create_conversation(client, project_id)["id"]

    text_res = client.post(
        f"/api/assistant/conversations/{cid}/messages",
        json={"content": "How should I block scene one?", "project_id": project_id},
    )
    assert text_res.status_code == 200
    assistant = text_res.json()["assistant_message"]
    assert assistant["content"] == "Mocked assistant answer."
    assert assistant["model_used"] == "gemini-3.8-flash"
    assert assistant["provider"] == "gemini"
    assert fake.text_calls == 1

    stream_res = client.post(
        f"/api/assistant/conversations/{cid}/messages/stream",
        json={"content": "Give me two lighting options.", "project_id": project_id},
    )
    assert stream_res.status_code == 200
    events = [
        json.loads(line[len("data: "):])
        for line in stream_res.text.splitlines()
        if line.startswith("data: ")
    ]
    chunks = "".join(event["text"] for event in events if event["type"] == "chunk")
    assert chunks == "Mocked stream."
    done = [event for event in events if event["type"] == "done"][-1]["message"]
    assert done["content"] == "Mocked stream."
    assert done["model_used"] == "gemini-3.8-flash"
    assert fake.stream_calls == 1


def test_assistant_surfaces_sanitized_provider_error(client, project_id, monkeypatch):
    monkeypatch.setattr(
        "app.services.assistant_service.get_llm_provider",
        lambda: _FailingAssistantLLM(),
    )
    cid = _create_conversation(client, project_id)["id"]

    res = client.post(
        f"/api/assistant/conversations/{cid}/messages",
        json={"content": "Draft a shot list.", "project_id": project_id},
    )
    assert res.status_code == 502
    assert "authentication" in res.json()["detail"].lower()

    history = client.get(f"/api/assistant/conversations/{cid}")
    assistant = history.json()["messages"][-1]
    assert assistant["status"] == "failed"
    assert assistant["metadata_info"]["error_category"] == "authentication"
    assert "401" in assistant["metadata_info"]["error_detail"]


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
