"""Typed LLM failures so callers can distinguish retryable outages from bad config."""

from typing import Optional


class LLMError(Exception):
    """Base class for provider failures.

    ``provider_detail`` carries an already-sanitized, human-readable extract of
    the upstream error. Callers may surface it to users or logs; it must never
    contain API keys or full prompts.
    """

    category = "llm_error"
    retryable = False

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        provider_detail: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.provider_detail = provider_detail


class LLMConfigurationError(LLMError):
    """Missing key, invalid model id, or other non-retryable configuration issue."""

    category = "configuration"
    retryable = False


class LLMModelUnavailableError(LLMConfigurationError):
    """The configured model id is invalid, retired, or unsupported."""

    category = "model_unavailable"
    retryable = False


class LLMAuthenticationError(LLMError):
    category = "authentication"
    retryable = False


class LLMRateLimitError(LLMError):
    """Quota / rate limit. Never retried automatically to avoid quota burn."""

    category = "rate_limit"
    retryable = False


class LLMTransientError(LLMError):
    """Timeout, connection reset, or 5xx. Safe to retry a small number of times."""

    category = "transient"
    retryable = True


class LLMTimeoutError(LLMTransientError):
    """The upstream call exceeded its deadline."""

    category = "timeout"
    retryable = True


class LLMServerError(LLMTransientError):
    """The upstream provider returned a 5xx / unavailable response."""

    category = "server_error"
    retryable = True


class LLMResponseError(LLMError):
    """Provider responded but the payload was empty or unparseable."""

    category = "response"
    retryable = False


class LLMStructuredResponseError(LLMResponseError):
    """Provider returned a payload that failed structured validation."""

    category = "invalid_response"
    retryable = False


def safe_http_status(error: LLMError) -> int:
    """Map provider failures to a safe HTTP status for API clients.

    Configuration, model, auth, and response-shape failures are server-side
    problems from the caller's perspective, so they surface as 502. Quota,
    provider outages, and timeouts keep their meaningful retryable status.
    """

    category = getattr(error, "category", "llm_error")
    if category == "rate_limit":
        return 429
    if category == "server_error":
        return 503
    if category == "timeout":
        return 504
    return 502
