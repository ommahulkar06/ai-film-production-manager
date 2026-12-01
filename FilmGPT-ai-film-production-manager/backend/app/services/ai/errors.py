"""Typed LLM failures so callers can distinguish retryable outages from bad config."""

from typing import Optional


class LLMError(Exception):
    """Base class for provider failures."""

    category = "llm_error"
    retryable = False

    def __init__(self, message: str, *, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMConfigurationError(LLMError):
    """Missing key, invalid model id, or other non-retryable configuration issue."""

    category = "configuration"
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


class LLMResponseError(LLMError):
    """Provider responded but the payload was empty or unparseable."""

    category = "response"
    retryable = False
