import asyncio
import json
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import BaseModel

from app.schemas import BudgetSuggestionList
from app.services.ai.base import LLMUsage
from app.services.ai.errors import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMModelUnavailableError,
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
    suggestion = {
        "title": "Bundle camera rentals",
        "detail": "Negotiate a package rate for the full shooting block.",
        "estimated_savings": "₹15,000",
    }
    parsed = BudgetSuggestionList.model_validate({"suggestions": [suggestion]})
    fake = _FakeModel(structured_result={"parsed": parsed, "parsing_error": None, "raw": None})

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
        data = asyncio.run(
            provider.generate_structured(
                "Review the budget",
                schema_name="BudgetSuggestionList",
                schema=BudgetSuggestionList,
            )
        )

    assert data["suggestions"][0]["title"] == "Bundle camera rentals"


def test_structured_validation_failure_is_reported():
    provider = _provider()
    fake = _FakeModel(
        structured_result={"parsed": None, "parsing_error": "bad schema", "raw": None}
    )
    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", return_value=fake):
        with pytest.raises(LLMResponseError):
            asyncio.run(
                provider.generate_structured("Review the budget", schema=BudgetSuggestionList)
            )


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
    assert isinstance(classify_exception(RuntimeError("weird payload")), LLMResponseError)

    # A retired or unknown model id must be distinguishable from generic config.
    missing_model = classify_exception(RuntimeError("404 model not found"), model="gemini-gone")
    assert isinstance(missing_model, LLMModelUnavailableError)
    assert missing_model.status_code == 404
    assert "gemini-gone" in str(missing_model)


def test_unavailable_model_falls_back_to_configured_secondary():
    provider = GeminiLLMProvider(model="gemini-primary", api_key="test-key")
    provider._demo_reason = None
    provider.fallback_model = "gemini-secondary"
    built_models: list[str] = []

    def build(**kwargs):
        built_models.append(kwargs["model"])
        if kwargs["model"] == "gemini-primary":
            return _FakeModel(error=RuntimeError("404 model not found"))
        return _FakeModel(message=_fake_message("Fallback answer"))

    with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", side_effect=build):
        result = asyncio.run(provider.generate_text_result("Write a scene"))

    assert built_models == ["gemini-primary", "gemini-secondary"]
    assert result.text == "Fallback answer"
    assert result.model == "gemini-secondary"
    assert result.used_fallback is True
    assert result.metadata["fallback_reason"] == "primary_model_unavailable"


def test_auth_and_quota_errors_never_use_fallback(monkeypatch):
    monkeypatch.setattr("app.services.ai.gemini_provider.asyncio.sleep", AsyncMock())
    for error, expected in (
        (RuntimeError("401 API key not valid"), LLMAuthenticationError),
        (RuntimeError("429 RESOURCE_EXHAUSTED quota"), LLMRateLimitError),
    ):
        provider = GeminiLLMProvider(model="gemini-primary", api_key="test-key")
        provider._demo_reason = None
        provider.fallback_model = "gemini-secondary"
        built_models: list[str] = []

        def build(_error=error, **kwargs):
            built_models.append(kwargs["model"])
            return _FakeModel(error=_error)

        with patch("app.services.ai.gemini_provider.ChatGoogleGenerativeAI", side_effect=build):
            with pytest.raises(expected):
                asyncio.run(provider.generate_text_result("Write a scene"))

        assert built_models == ["gemini-primary"]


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
