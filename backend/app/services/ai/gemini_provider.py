import asyncio
import json
import logging
from typing import Any, AsyncIterator, Dict, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings
from app.services.ai.base import (
    LLMProvider,
    LLMStreamChunk,
    LLMTextResult,
    LLMUsage,
)
from app.services.ai.demo_provider import DemoLLMProvider
from app.services.ai.errors import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMRateLimitError,
    LLMResponseError,
    LLMTransientError,
)

logger = logging.getLogger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
MAX_TRANSIENT_ATTEMPTS = 2


def _content_to_text(content: Any) -> str:
    """Normalize LangChain message content (str or content blocks) to text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return str(content or "")


def _usage_from_message(message: Any) -> LLMUsage:
    usage = getattr(message, "usage_metadata", None)
    if isinstance(usage, dict):
        return LLMUsage(
            input_tokens=int(usage.get("input_tokens") or 0),
            output_tokens=int(usage.get("output_tokens") or 0),
            total_tokens=int(usage.get("total_tokens") or 0),
        )
    metadata = getattr(message, "response_metadata", {}) or {}
    usage_meta = metadata.get("usage_metadata") if isinstance(metadata, dict) else None
    if isinstance(usage_meta, dict):
        return LLMUsage(
            input_tokens=int(usage_meta.get("prompt_token_count") or usage_meta.get("input_tokens") or 0),
            output_tokens=int(usage_meta.get("candidates_token_count") or usage_meta.get("output_tokens") or 0),
            total_tokens=int(usage_meta.get("total_token_count") or usage_meta.get("total_tokens") or 0),
        )
    return LLMUsage()


def _finish_reason(message: Any) -> Optional[str]:
    metadata = getattr(message, "response_metadata", {}) or {}
    if isinstance(metadata, dict):
        return metadata.get("finish_reason") or metadata.get("finishReason")
    return None


def classify_exception(exc: Exception) -> LLMError:
    """Map SDK/network exceptions to a small, explicit error taxonomy."""
    if isinstance(exc, LLMError):
        return exc

    text = f"{type(exc).__name__}: {exc}".lower()
    status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)

    if any(token in text for token in ("429", "resource_exhausted", "quota", "rate limit", "ratelimit")):
        return LLMRateLimitError("Gemini quota or rate limit reached.", status_code=status_code)
    if any(token in text for token in ("401", "403", "api key", "unauthenticated", "permission_denied", "forbidden")):
        return LLMAuthenticationError("Gemini rejected the API credentials.", status_code=status_code)
    if any(token in text for token in ("invalid model", "model not found", "not found for model", "404")):
        return LLMConfigurationError("Gemini model id is invalid or unavailable.", status_code=status_code)
    if any(
        token in text
        for token in ("timeout", "timed out", "connection", "network", "unavailable", "503", "500", "502", "504")
    ):
        return LLMTransientError("Gemini is temporarily unavailable.", status_code=status_code)
    if isinstance(status_code, int) and status_code >= 500:
        return LLMTransientError("Gemini returned a server error.", status_code=status_code)
    return LLMResponseError("Gemini returned an unexpected response.")


class GeminiLLMProvider(LLMProvider):
    """Async LangChain-backed Gemini provider with explicit provenance and no request state."""

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None) -> None:
        self.api_key = api_key or settings.LLM_API_KEY or settings.GEMINI_API_KEY
        self.model = (model or settings.LLM_MODEL or DEFAULT_GEMINI_MODEL).strip()
        if not self.model:
            raise LLMConfigurationError("No Gemini model is configured.")

        self._fallback = DemoLLMProvider()
        self._demo_reason = self._resolve_demo_reason()

    def _resolve_demo_reason(self) -> Optional[str]:
        if settings.DEMO_MODE:
            return "demo_mode"
        if not self.api_key:
            return "missing_api_key"
        return None

    @property
    def is_demo(self) -> bool:
        return self._demo_reason is not None

    @property
    def model_name(self) -> str:
        if self.is_demo:
            return f"{self._fallback.model_name} (Demo Mode Active)"
        return self.model

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _sanitize(self, text: str) -> str:
        if self.api_key and self.api_key in text:
            return text.replace(self.api_key, "[REDACTED_API_KEY]")
        return text

    def _build_model(self, *, temperature: float, max_tokens: int) -> ChatGoogleGenerativeAI:
        if self.is_demo:
            raise LLMConfigurationError("Gemini is not configured for live calls.")
        return ChatGoogleGenerativeAI(
            api_key=self.api_key,
            model=self.model,
            temperature=temperature,
            max_output_tokens=max_tokens,
            max_retries=0,
            timeout=60,
        )

    @staticmethod
    def _messages(prompt: str, system_prompt: Optional[str]) -> list:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        return messages

    async def _sleep_before_retry(self, attempt: int) -> None:
        # Bounded exponential backoff; never used for quota/rate-limit errors.
        await asyncio.sleep(0.4 * (2 ** attempt))

    async def generate_text_result(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> LLMTextResult:
        if self.is_demo:
            text = await self._fallback.generate_text(prompt, system_prompt, max_tokens, temperature)
            return LLMTextResult(
                text=text,
                model=self._fallback.model_name,
                provider="demo",
                used_fallback=True,
                metadata={"fallback_reason": self._demo_reason},
            )

        last_error: Optional[LLMError] = None
        for attempt in range(MAX_TRANSIENT_ATTEMPTS):
            try:
                model = self._build_model(temperature=temperature, max_tokens=max_tokens)
                response = await model.ainvoke(self._messages(prompt, system_prompt))
                text = _content_to_text(response.content).strip()
                if not text:
                    raise LLMResponseError("Gemini returned an empty response.")
                return LLMTextResult(
                    text=text,
                    model=self.model,
                    provider="gemini",
                    usage=_usage_from_message(response),
                    finish_reason=_finish_reason(response),
                )
            except Exception as exc:
                last_error = classify_exception(exc)
                logger.warning(
                    "Gemini generate_text attempt %s/%s failed (%s): %s",
                    attempt + 1,
                    MAX_TRANSIENT_ATTEMPTS,
                    last_error.category,
                    self._sanitize(str(exc)),
                )
                if not last_error.retryable:
                    raise last_error
                if attempt + 1 < MAX_TRANSIENT_ATTEMPTS:
                    await self._sleep_before_retry(attempt)

        raise last_error or LLMResponseError("Gemini text generation failed.")

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        result = await self.generate_text_result(prompt, system_prompt, max_tokens, temperature)
        return result.text

    async def generate_structured(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        schema_name: Optional[str] = None,
        schema: Optional[Any] = None,
    ) -> Dict[str, Any]:
        if self.is_demo:
            return await self._fallback.generate_structured(prompt, system_prompt, schema_name, schema)

        last_error: Optional[LLMError] = None
        for attempt in range(MAX_TRANSIENT_ATTEMPTS):
            try:
                if schema is not None:
                    model = self._build_model(temperature=0.2, max_tokens=8192)
                    runnable = model.with_structured_output(schema, include_raw=True)
                    response = await runnable.ainvoke(self._messages(prompt, system_prompt))
                    if isinstance(response, dict):
                        parsed = response.get("parsed")
                        parsing_error = response.get("parsing_error")
                        raw = response.get("raw")
                    else:
                        parsed, parsing_error, raw = response, None, None

                    if parsing_error:
                        raise LLMResponseError(f"Structured output failed validation: {parsing_error}")
                    if parsed is None:
                        raise LLMResponseError("Gemini returned no structured output.")
                    if hasattr(parsed, "model_dump"):
                        return parsed.model_dump()
                    if isinstance(parsed, dict):
                        return parsed
                    raise LLMResponseError("Gemini structured output had an unsupported shape.")

                json_prompt = (
                    f"{prompt}\n\nReturn ONLY a single valid JSON object. "
                    "Do not wrap it in markdown code fences."
                )
                result = await self.generate_text_result(
                    json_prompt,
                    system_prompt=system_prompt,
                    max_tokens=8192,
                    temperature=0.2,
                )
                return self._parse_json_object(result.text)
            except Exception as exc:
                last_error = classify_exception(exc)
                logger.warning(
                    "Gemini generate_structured attempt %s/%s failed (%s): %s",
                    attempt + 1,
                    MAX_TRANSIENT_ATTEMPTS,
                    last_error.category,
                    self._sanitize(str(exc)),
                )
                if not last_error.retryable:
                    raise last_error
                if attempt + 1 < MAX_TRANSIENT_ATTEMPTS:
                    await self._sleep_before_retry(attempt)

        raise last_error or LLMResponseError("Gemini structured generation failed.")

    @staticmethod
    def _parse_json_object(text: str) -> Dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        try:
            parsed = json.loads(cleaned.strip())
        except json.JSONDecodeError as exc:
            raise LLMResponseError(f"Gemini returned invalid JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise LLMResponseError("Gemini JSON response was not an object.")
        return parsed

    async def stream_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> AsyncIterator[LLMStreamChunk]:
        if self.is_demo:
            text = await self._fallback.generate_text(prompt, system_prompt, max_tokens, temperature)
            yield LLMStreamChunk(
                text=text,
                model=self._fallback.model_name,
                provider="demo",
                used_fallback=True,
                done=False,
            )
            yield LLMStreamChunk(
                model=self._fallback.model_name,
                provider="demo",
                used_fallback=True,
                done=True,
            )
            return

        model = self._build_model(temperature=temperature, max_tokens=max_tokens)
        last_usage: Optional[LLMUsage] = None
        try:
            async for chunk in model.astream(self._messages(prompt, system_prompt)):
                text = _content_to_text(chunk.content)
                usage = _usage_from_message(chunk)
                if usage.total_tokens:
                    last_usage = usage
                if text:
                    yield LLMStreamChunk(
                        text=text,
                        model=self.model,
                        provider="gemini",
                        usage=None,
                    )
        except Exception as exc:
            error = classify_exception(exc)
            logger.warning("Gemini stream failed (%s): %s", error.category, self._sanitize(str(exc)))
            raise error

        yield LLMStreamChunk(
            model=self.model,
            provider="gemini",
            usage=last_usage,
            done=True,
        )
