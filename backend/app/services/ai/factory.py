from app.core.config import settings
from app.services.ai.base import (
    LLMProvider,
    EmbeddingProvider,
    ImageGenerationProvider,
    SpeechToTextProvider,
    TranslationProvider
)
from app.services.ai.errors import LLMConfigurationError
from app.services.ai.openai_provider import (
    OpenAICompatibleLLMProvider,
    OpenAIEmbeddingProvider
)
from app.services.ai.finetuned_provider import FineTunedLLMProvider
from app.services.ai.demo_provider import (
    DemoLLMProvider,
    DemoEmbeddingProvider,
    DemoImageGenerationProvider,
    DemoSpeechToTextProvider,
    DemoTranslationProvider
)


def get_llm_provider() -> LLMProvider:
    """Build a provider for the current settings.

    A new instance is returned per call. Providers are stateless after the
    request-scoped screenplay cache was removed, so a process-wide singleton
    only created stale configuration in tests and after env changes.
    """
    if settings.FINETUNED_MODEL_ENABLED and settings.FINETUNED_MODEL_BASE_URL:
        return FineTunedLLMProvider()
    # Explicit demo mode is the only path that silently returns demo output.
    # A missing key in live mode must surface as a configuration error instead
    # of quietly producing sample text.
    if settings.DEMO_MODE:
        return DemoLLMProvider()

    provider = settings.LLM_PROVIDER.strip().lower()
    if provider in ("gemini", "google", "google-genai"):
        from app.services.ai.gemini_provider import GeminiLLMProvider
        return GeminiLLMProvider()
    if provider in ("openai", "openai_compatible", "compatible"):
        return OpenAICompatibleLLMProvider()
    raise LLMConfigurationError(f"Unsupported LLM_PROVIDER: {settings.LLM_PROVIDER!r}")


def get_embedding_provider() -> EmbeddingProvider:
    if settings.DEMO_MODE or not settings.EMBEDDING_API_KEY:
        return DemoEmbeddingProvider()
    return OpenAIEmbeddingProvider()


def get_image_provider() -> ImageGenerationProvider:
    # Only the deterministic SVG storyboard generator ships today. External
    # image providers are intentionally not faked; add one here when supported.
    return DemoImageGenerationProvider()


def get_speech_provider() -> SpeechToTextProvider:
    # Only the deterministic transcript stub ships today.
    return DemoSpeechToTextProvider()


def get_translation_provider() -> TranslationProvider:
    from app.services.ai.translation_provider import LLMTranslationProvider

    provider = settings.TRANSLATION_PROVIDER.strip().lower()
    if provider in ("llm", "gemini", "openai", "openai_compatible") and settings.LLM_API_KEY and not settings.DEMO_MODE:
        return LLMTranslationProvider()
    return DemoTranslationProvider()
