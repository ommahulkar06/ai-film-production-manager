import asyncio
import json
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import BaseModel

from app.schemas import ShotListResponse
from app.services.ai.base import LLMUsage
from app.services.ai.errors import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMRateLimitError,
    LLMResponseError,
    LLMTransientError,
)
from app.services.ai.gemini_provider import GeminiLLMProvider, classify_exception


class _FakeModel:
    def __init__(self, *, message=None, error=None, chunks=None, structured_result=None):
        self.message = message
        self.error = error
        self.chunks = chunks or []
        self.structured_result = structured_result
        self.invoke_count = 0

    async def ainvoke(self, _messages):
        self.invoke_count += 1
        if self.error is not None:
            raise self.error
        return self.message

    def with_structured_output(self, _schema, include_raw=False):
        model = self

        class _Structured:
            async def ainvoke(self, _messages):
                model.invoke_count += 1
                if model.error is not None:
                    raise model.error
                return model.structured_result

        return _Structured()

    async def astream(self, _messages):
        for chunk in self.chunks:
            yield chunk


def _fake_message(text="Hello from Gemini", usage=None, finish="STOP"):
    return SimpleNamespace(
        content=text,
        usage_metadata=usage or {"input_tokens": 3, "output_tokens": 5, "total_tokens": 8},
        response_metadata={"finish_reason": finish},
    )


def _provider():
    provider = GeminiLLMProvider(model="gemini-2.5-flash", api_key="test-key")
    # Tests run with DEMO_MODE=true; force the live code path with a fake model.
    provider._demo_reason = None
    return provider


def test_demo_mode_never_calls_google():
    provider = GeminiLLMProvider(model="gemini-2.5-flash", api_key="test-key")
    provider._demo_reason = "demo_mode"
    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI") as model_cls:
        text = asyncio.run(provider.generate_text("Write a scene"))
    assert text
    model_cls.assert_not_called()
    assert provider.model_name.endswith("(Demo Mode Active)")


def test_generate_text_returns_usage_and_provenance():
    provider = _provider()
    fake = _FakeModel(message=_fake_message())

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake) as model_cls:
        result = asyncio.run(provider.generate_text_result("Write a scene"))

    assert result.text == "Hello from Gemini"
    assert result.provider == "gemini"
    assert result.model == "gemini-2.5-flash"
    assert result.used_fallback is False
    assert result.finish_reason == "STOP"
    assert result.usage == LLMUsage(input_tokens=3, output_tokens=5, total_tokens=8)
    assert model_cls.call_count == 1


def test_transient_error_is_retried_once(monkeypatch):
    provider = _provider()
    fake = _FakeModel(message=_fake_message())
    calls = {"count": 0}

    async def flaky(_messages):
        calls["count"] += 1
        if calls["count"] == 1:
            raise TimeoutError("timed out")
        return _fake_message("Recovered")

    fake.ainvoke = flaky  # type: ignore[assignment]
    monkeypatch.setattr("app.services.ai.gemini_provider.asyncio.sleep", AsyncMock())

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
        result = asyncio.run(provider.generate_text_result("Write a scene"))

    assert result.text == "Recovered"
    assert calls["count"] == 2


def test_rate_limit_is_never_retried(monkeypatch):
    provider = _provider()
    fake = _FakeModel(message=_fake_message())
    fake.error = RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded")
    monkeypatch.setattr("app.services.ai.gemini_provider.asyncio.sleep", AsyncMock())

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake) as model_cls:
        with pytest.raises(LLMRateLimitError):
            asyncio.run(provider.generate_text_result("Write a scene"))

    assert fake.invoke_count == 1
    assert model_cls.call_count == 1


def test_structured_output_is_validated():
    provider = _provider()
    shot = {
        "shot_number": 1,
        "shot_type": "Close-Up",
        "framing": "Close-Up",
        "camera_angle": "Eye Level",
        "camera_movement": "Static",
        "lens": "85mm",
        "composition": "Centered",
        "lighting": "Soft key",
        "depth_of_field": "Shallow",
        "subject": "Ravi",
        "purpose": "Reveal emotion",
        "reason": "An 85mm close-up isolates the performance.",
    }
    parsed = ShotListResponse.model_validate({"shots": [shot]})
    fake = _FakeModel(structured_result={"parsed": parsed, "parsing_error": None, "raw": None})

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
        data = asyncio.run(
            provider.generate_structured(
                "Plan shots", schema_name="ShotListResponse", schema=ShotListResponse
            )
        )

    assert data["shots"][0]["shot_type"] == "Close-Up"


def test_structured_validation_failure_is_reported():
    provider = _provider()
    fake = _FakeModel(
        structured_result={"parsed": None, "parsing_error": "bad schema", "raw": None}
    )
    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
        with pytest.raises(LLMResponseError):
            asyncio.run(provider.generate_structured("Plan shots", schema=ShotListResponse))


def test_streaming_yields_chunks_and_final_usage():
    provider = _provider()
    chunks = [
        SimpleNamespace(content="Once ", usage_metadata={}, response_metadata={}),
        SimpleNamespace(
            content="upon a time.",
            usage_metadata={"input_tokens": 2, "output_tokens": 4, "total_tokens": 6},
            response_metadata={},
        ),
    ]
    fake = _FakeModel(chunks=chunks)

    async def collect():
        events = []
        async for event in provider.stream_text("Tell a story"):
            events.append(event)
        return events

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
        events = asyncio.run(collect())

    assert "".join(e.text for e in events) == "Once upon a time."
    assert events[-1].done is True
    assert events[-1].usage.total_tokens == 6


def test_provider_does_not_share_mutable_request_state():
    provider = _provider()

    async def run(text):
        fake = _FakeModel(message=_fake_message(text))
        with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
            return await provider.generate_text(text)

    assert asyncio.run(run("first")) == "first"
    assert asyncio.run(run("second")) == "second"


def test_classify_exception_taxonomy():
    assert isinstance(classify_exception(RuntimeError("429 quota")), LLMRateLimitError)
    assert isinstance(classify_exception(RuntimeError("401 API key invalid")), LLMAuthenticationError)
    assert isinstance(classify_exception(RuntimeError("invalid model id")), LLMConfigurationError)
    assert isinstance(classify_exception(TimeoutError("connection timed out")), LLMTransientError)
    assert isinstance(classify_exception(RuntimeError("weird payload")), LLMResponseError)


@pytest.mark.skipif(
    os.environ.get("RUN_GEMINI_LIVE_TEST", "").strip().lower() != "true"
    or not os.environ.get("GEMINI_API_KEY"),
    reason="Live Gemini test is opt-in via RUN_GEMINI_LIVE_TEST=true and GEMINI_API_KEY",
)
def test_live_gemini_smoke():
    provider = GeminiLLMProvider(api_key=os.environ["GEMINI_API_KEY"])
    provider._demo_reason = None
    result = asyncio.run(
        provider.generate_text_result("Reply with the single word: ready", temperature=0.0)
    )
    assert result.text.strip()
    assert result.provider == "gemini"
