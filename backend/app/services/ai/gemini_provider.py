import asyncio
import json
import logging
from typing import Any, AsyncIterator, Callable, Dict, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings
from app.services.ai.base import (
    LLMProvider,
    LLMStreamChunk,
    LLMStructuredResult,
    LLMTextResult,
    LLMUsage,
)
from app.services.ai.demo_provider import DemoLLMProvider
from app.services.ai.errors import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMModelUnavailableError,
    LLMRateLimitError,
    LLMResponseError,
    LLMServerError,
    LLMStructuredResponseError,
    LLMTimeoutError,
    LLMTransientError,
)

logger = logging.getLogger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
DEFAULT_GEMINI_FALLBACK_MODEL = "gemini-3.5-flash-lite"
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


def _status_code(exc: Exception) -> Optional[int]:
    """Best-effort extraction of an HTTP status from SDK exceptions."""
    candidates = [getattr(exc, "status_code", None), getattr(exc, "code", None)]
    response = getattr(exc, "response", None)
    candidates.append(getattr(response, "status_code", None))
    for value in candidates:
        if isinstance(value, int):
            return value
    return None


def classify_exception(
    exc: Exception,
    *,
    sanitize: Optional[Callable[[str], str]] = None,
    model: Optional[str] = None,
) -> LLMError:
    """Map SDK/network exceptions to a small, explicit error taxonomy.

    The returned error keeps a sanitized ``provider_detail`` so callers can show
    an actionable message without ever printing credentials.
    """
    if isinstance(exc, LLMError):
        return exc

    text = f"{type(exc).__name__}: {exc}".lower()
    detail = sanitize(text) if sanitize else text
    detail = (detail or "").strip()[:400]
    status_code = _status_code(exc)

    if status_code == 429 or any(
        token in text for token in ("429", "resource_exhausted", "quota", "rate limit", "ratelimit")
    ):
        return LLMRateLimitError(
            "Gemini quota or rate limit reached. Wait before retrying.",
            status_code=status_code or 429,
            provider_detail=detail,
        )

    if status_code in (401, 403) or any(
        token in text
        for token in (
            "401",
            "403",
            "api key not valid",
            "api_key_invalid",
            "invalid api key",
            "api key invalid",
            "unauthenticated",
            "permission_denied",
            "forbidden",
            "credentials",
        )
    ):
        return LLMAuthenticationError(
            "Gemini rejected the API credentials. Check GEMINI_API_KEY.",
            status_code=status_code or 401,
            provider_detail=detail,
        )

    model_markers = (
        "model not found",
        "not found for model",
        "is not found",
        "no such model",
        "invalid model",
        "unsupported model",
        "model_not_found",
        "not supported for generatecontent",
        "does not support generatecontent",
        "is not supported",
    )
    if status_code == 404 or any(token in text for token in model_markers):
        label = f"'{model}'" if model else "the configured Gemini model"
        return LLMModelUnavailableError(
            f"Gemini model {label} is invalid or unavailable. Set LLM_MODEL to a supported model.",
            status_code=status_code or 404,
            provider_detail=detail,
        )

    if any(token in text for token in ("timeout", "timed out", "deadline exceeded", "read timed out")):
        return LLMTimeoutError(
            "Gemini timed out before completing the request.",
            status_code=status_code or 504,
            provider_detail=detail,
        )

    if (isinstance(status_code, int) and status_code >= 500) or any(
        token in text
        for token in ("503", "500", "502", "504", "unavailable", "internal error", "server error", "overloaded")
    ):
        return LLMServerError(
            "Gemini is temporarily unavailable (server error).",
            status_code=status_code or 503,
            provider_detail=detail,
        )

    if any(
        token in text
        for token in ("connection", "network", "reset by peer", "temporary failure", "dns", "ssl", "eof")
    ):
        return LLMTransientError(
            "Gemini could not be reached over the network.",
            status_code=status_code,
            provider_detail=detail,
        )

    return LLMResponseError(
        "Gemini returned an unexpected response.",
        status_code=status_code,
        provider_detail=detail,
    )


class GeminiLLMProvider(LLMProvider):
    """Async LangChain-backed Gemini provider with explicit provenance and fallback.

    The primary model is always tried first. A configured fallback model is used
    only when the primary model id is rejected as invalid/unavailable. Auth,
    quota, timeout, and response-shape errors are never silently retried against
    another model.
    """

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None) -> None:
        self.api_key = (api_key or settings.LLM_API_KEY or settings.GEMINI_API_KEY or "").strip()
        configured_model = (model or settings.LLM_MODEL or DEFAULT_GEMINI_MODEL).strip()
        if not configured_model:
            raise LLMConfigurationError("No Gemini model is configured. Set LLM_MODEL.")
        self.model = configured_model

        fallback = (settings.LLM_FALLBACK_MODEL or DEFAULT_GEMINI_FALLBACK_MODEL).strip()
        self.fallback_model = fallback if fallback and fallback != configured_model else ""
        self.max_attempts = MAX_TRANSIENT_ATTEMPTS
        self._fallback = DemoLLMProvider()
        self._demo_reason = self._resolve_demo_reason()

    def _resolve_demo_reason(self) -> Optional[str]:
        # Only an explicit DEMO_MODE enables demo output. A missing key is a
        # configuration failure that must be surfaced, not hidden.
        if settings.DEMO_MODE:
            return "demo_mode"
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

    @property
    def configured_models(self) -> list[str]:
        models = [self.model]
        if self.fallback_model:
            models.append(self.fallback_model)
        return models

    def _sanitize(self, text: str) -> str:
        if self.api_key and self.api_key in text:
            return text.replace(self.api_key, "[REDACTED_API_KEY]")
        return text

    def _model_candidates(self) -> list[str]:
        return self.configured_models

    def _build_model(
        self,
        model_name: Optional[str] = None,
        *,
        temperature: float,
        max_tokens: int,
    ) -> ChatGoogleGenerativeAI:
        if self.is_demo:
            raise LLMConfigurationError("Gemini is not configured for live calls.")
        if not self.api_key:
            raise LLMConfigurationError(
                "GEMINI_API_KEY is not set. Live Gemini calls are disabled.",
                provider_detail="Set GEMINI_API_KEY (or LLM_API_KEY) in the environment.",
            )
        return ChatGoogleGenerativeAI(
            api_key=self.api_key,
            model=model_name or self.model,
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

    async def _run_with_retries(self, model_name: str, operation):
        """Run one model operation, retrying only transient failures."""
        attempts = max(1, int(self.max_attempts or 1))
        last_error: Optional[LLMError] = None
        for attempt in range(attempts):
            try:
                return await operation(model_name)
            except Exception as exc:
                last_error = classify_exception(
                    exc, sanitize=self._sanitize, model=model_name
                )
                logger.warning(
                    "Gemini model %s attempt %s/%s failed (%s): %s",
                    model_name,
                    attempt + 1,
                    attempts,
                    last_error.category,
                    self._sanitize(str(exc)),
                )
                if not last_error.retryable:
                    raise last_error
                if attempt + 1 < attempts:
                    await self._sleep_before_retry(attempt)
        raise last_error or LLMResponseError("Gemini call failed.")

    @staticmethod
    def _fallback_metadata(used_fallback: bool) -> Dict[str, Any]:
        if used_fallback:
            return {"fallback_reason": "primary_model_unavailable"}
        return {}

    async def _generate_text_once(
        self,
        model_name: str,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> LLMTextResult:
        model = self._build_model(
            model_name, temperature=temperature, max_tokens=max_tokens
        )
        response = await model.ainvoke(self._messages(prompt, system_prompt))
        text = _content_to_text(response.content).strip()
        if not text:
            raise LLMResponseError("Gemini returned an empty response.")
        used_fallback = model_name != self.model
        return LLMTextResult(
            text=text,
            model=model_name,
            provider="gemini",
            used_fallback=used_fallback,
            usage=_usage_from_message(response),
            finish_reason=_finish_reason(response),
            metadata=self._fallback_metadata(used_fallback),
        )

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

        candidates = self._model_candidates()
        for index, model_name in enumerate(candidates):
            try:
                return await self._run_with_retries(
                    model_name,
                    lambda name: self._generate_text_once(
                        name, prompt, system_prompt, max_tokens, temperature
                    ),
                )
            except LLMModelUnavailableError:
                if index + 1 < len(candidates):
                    logger.warning(
                        "Primary Gemini model %s is unavailable; trying fallback %s.",
                        model_name,
                        candidates[index + 1],
                    )
                    continue
                raise
        raise LLMResponseError("Gemini text generation failed.")

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        result = await self.generate_text_result(prompt, system_prompt, max_tokens, temperature)
        return result.text

    async def _generate_structured_once(
        self,
        model_name: str,
        prompt: str,
        system_prompt: Optional[str],
        schema_name: Optional[str],
        schema: Optional[Any],
    ) -> LLMStructuredResult:
        if schema is not None:
            model = self._build_model(model_name, temperature=0.2, max_tokens=8192)
            runnable = model.with_structured_output(schema, include_raw=True)
            response = await runnable.ainvoke(self._messages(prompt, system_prompt))
            if isinstance(response, dict):
                parsed = response.get("parsed")
                parsing_error = response.get("parsing_error")
            else:
                parsed, parsing_error = response, None

            if parsing_error:
                raise LLMStructuredResponseError(
                    f"Structured output failed validation: {parsing_error}"
                )
            if parsed is None:
                raise LLMStructuredResponseError("Gemini returned no structured output.")
            if hasattr(parsed, "model_dump"):
                data = parsed.model_dump()
            elif isinstance(parsed, dict):
                data = parsed
            else:
                raise LLMStructuredResponseError(
                    "Gemini structured output had an unsupported shape."
                )
        else:
            json_prompt = (
                f"{prompt}\n\nReturn ONLY a single valid JSON object. "
                "Do not wrap it in markdown code fences."
            )
            model = self._build_model(model_name, temperature=0.2, max_tokens=8192)
            response = await model.ainvoke(self._messages(json_prompt, system_prompt))
            text = _content_to_text(response.content)
            data = self._parse_json_object(text)

        used_fallback = model_name != self.model
        return LLMStructuredResult(
            data=data,
            model=model_name,
            provider="gemini",
            used_fallback=used_fallback,
            metadata=self._fallback_metadata(used_fallback),
        )

    async def generate_structured_result(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        schema_name: Optional[str] = None,
        schema: Optional[Any] = None,
    ) -> LLMStructuredResult:
        if self.is_demo:
            data = await self._fallback.generate_structured(
                prompt, system_prompt, schema_name, schema
            )
            return LLMStructuredResult(
                data=data,
                model=self._fallback.model_name,
                provider="demo",
                used_fallback=True,
                metadata={"fallback_reason": self._demo_reason},
            )

        candidates = self._model_candidates()
        for index, model_name in enumerate(candidates):
            try:
                return await self._run_with_retries(
                    model_name,
                    lambda name: self._generate_structured_once(
                        name, prompt, system_prompt, schema_name, schema
                    ),
                )
            except LLMModelUnavailableError:
                if index + 1 < len(candidates):
                    logger.warning(
                        "Primary Gemini model %s is unavailable for structured output; trying fallback %s.",
                        model_name,
                        candidates[index + 1],
                    )
                    continue
                raise
        raise LLMStructuredResponseError("Gemini structured generation failed.")

    async def generate_structured(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        schema_name: Optional[str] = None,
        schema: Optional[Any] = None,
    ) -> Dict[str, Any]:
        result = await self.generate_structured_result(
            prompt, system_prompt, schema_name, schema
        )
        return result.data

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
            raise LLMStructuredResponseError(
                f"Gemini returned invalid JSON: {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise LLMStructuredResponseError("Gemini JSON response was not an object.")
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

        candidates = self._model_candidates()
        for index, model_name in enumerate(candidates):
            last_usage: Optional[LLMUsage] = None
            emitted = False
            try:
                model = self._build_model(
                    model_name, temperature=temperature, max_tokens=max_tokens
                )
                async for chunk in model.astream(self._messages(prompt, system_prompt)):
                    text = _content_to_text(chunk.content)
                    usage = _usage_from_message(chunk)
                    if usage.total_tokens:
                        last_usage = usage
                    if text:
                        emitted = True
                        yield LLMStreamChunk(
                            text=text,
                            model=model_name,
                            provider="gemini",
                            usage=None,
                        )
            except Exception as exc:
                error = classify_exception(
                    exc, sanitize=self._sanitize, model=model_name
                )
                logger.warning(
                    "Gemini stream failed on model %s (%s): %s",
                    model_name,
                    error.category,
                    self._sanitize(str(exc)),
                )
                # A stream that already produced text cannot be replayed safely.
                if (
                    not emitted
                    and isinstance(error, LLMModelUnavailableError)
                    and index + 1 < len(candidates)
                ):
                    logger.warning(
                        "Primary Gemini model %s is unavailable for streaming; trying fallback %s.",
                        model_name,
                        candidates[index + 1],
                    )
                    continue
                raise error

            if not emitted:
                raise LLMResponseError("Gemini returned an empty streaming response.")

            used_fallback = model_name != self.model
            yield LLMStreamChunk(
                model=model_name,
                provider="gemini",
                used_fallback=used_fallback,
                usage=last_usage,
                done=True,
            )
            return

        raise LLMResponseError("Gemini streaming failed.")
