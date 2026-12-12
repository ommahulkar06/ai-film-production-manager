from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, List, Optional


@dataclass
class LLMUsage:
    """Normalized token usage reported by a provider."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def model_dump(self) -> Dict[str, int]:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class LLMTextResult:
    """Text plus honest provenance for a single LLM call."""

    text: str
    model: str
    provider: str
    used_fallback: bool = False
    usage: LLMUsage = field(default_factory=LLMUsage)
    finish_reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMStructuredResult:
    """Structured payload plus honest provenance for a single LLM call."""

    data: Dict[str, Any]
    model: str
    provider: str
    used_fallback: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMStreamChunk:
    """A streaming delta. The final chunk sets ``done`` and may carry usage."""

    text: str = ""
    model: str = ""
    provider: str = ""
    used_fallback: bool = False
    usage: Optional[LLMUsage] = None
    done: bool = False


class LLMProvider(ABC):
    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """Generate free-form creative text (screenplay, dialogue, reasoning)."""
        pass

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        schema_name: Optional[str] = None,
        schema: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Generate structured JSON conforming to the specified schema."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Name of the active model."""
        pass

    @property
    def provider_name(self) -> str:
        return self.__class__.__name__

    async def generate_text_result(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> LLMTextResult:
        """Return text with provenance. Providers should override for richer metadata."""
        text = await self.generate_text(prompt, system_prompt, max_tokens, temperature)
        return LLMTextResult(text=text, model=self.model_name, provider=self.provider_name)

    async def generate_structured_result(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        schema_name: Optional[str] = None,
        schema: Optional[Any] = None,
    ) -> LLMStructuredResult:
        """Return structured data with provenance. Providers should override."""
        data = await self.generate_structured(prompt, system_prompt, schema_name, schema)
        return LLMStructuredResult(
            data=data,
            model=self.model_name,
            provider=self.provider_name,
        )

    async def stream_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> AsyncIterator[LLMStreamChunk]:
        """Yield streaming deltas. The base implementation yields one full chunk."""
        result = await self.generate_text_result(prompt, system_prompt, max_tokens, temperature)
        yield LLMStreamChunk(
            text=result.text,
            model=result.model,
            provider=result.provider,
            used_fallback=result.used_fallback,
            usage=result.usage,
            done=False,
        )
        yield LLMStreamChunk(
            model=result.model,
            provider=result.provider,
            used_fallback=result.used_fallback,
            usage=result.usage,
            done=True,
        )


class EmbeddingProvider(ABC):
    @abstractmethod
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate float vector embedding for given text."""
        pass


class ImageGenerationProvider(ABC):
    @abstractmethod
    async def generate_storyboard_image(self, prompt: str, scene_id: str, shot_number: int, aspect_ratio: str = "16:9") -> str:
        """Generate storyboard frame image and return URL or data URI."""
        pass


class SpeechToTextProvider(ABC):
    @abstractmethod
    async def transcribe_audio(self, audio_bytes: bytes, filename: str) -> str:
        """Transcribe audio recording to script text."""
        pass


class TranslationProvider(ABC):
    @abstractmethod
    async def translate_text(self, text: str, source_lang: str, target_lang: str, glossary: Optional[Dict[str, str]] = None) -> str:
        """Translate text while preserving screenplay formatting and terminology."""
        pass
