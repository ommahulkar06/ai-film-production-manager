import json
import logging
from typing import Dict, Any, List, Optional
import httpx
from app.core.config import settings
from app.services.ai.base import (
    LLMProvider,
    LLMTextResult,
    EmbeddingProvider,
    ImageGenerationProvider,
    SpeechToTextProvider,
    TranslationProvider
)
from app.services.ai.demo_provider import (
    DemoLLMProvider,
    DemoEmbeddingProvider,
    DemoImageGenerationProvider,
    DemoSpeechToTextProvider,
    DemoTranslationProvider
)

logger = logging.getLogger(__name__)


class OpenAICompatibleLLMProvider(LLMProvider):
    def __init__(self):
        self.api_key = settings.LLM_API_KEY
        self.base_url = settings.LLM_BASE_URL.rstrip("/")
        self.model = settings.LLM_MODEL
        self._fallback = DemoLLMProvider()

    @property
    def model_name(self) -> str:
        if not self.api_key or settings.DEMO_MODE:
            return f"{self._fallback.model_name} (Demo Mode Active)"
        return self.model

    @property
    def provider_name(self) -> str:
        return "openai_compatible"

    async def generate_text_result(self, prompt: str, system_prompt: Optional[str] = None, max_tokens: int = 4096, temperature: float = 0.7) -> LLMTextResult:
        text = await self.generate_text(prompt, system_prompt, max_tokens, temperature)
        used_fallback = (not self.api_key) or settings.DEMO_MODE
        return LLMTextResult(
            text=text,
            model=self._fallback.model_name if used_fallback else self.model,
            provider="demo" if used_fallback else self.provider_name,
            used_fallback=used_fallback,
        )

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        if not self.api_key or settings.DEMO_MODE:
            return await self._fallback.generate_text(prompt, system_prompt, max_tokens, temperature)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                res = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    return data["choices"][0]["message"]["content"]
                logger.warning(f"OpenAI LLM failed with status {res.status_code}: {res.text}. Falling back to demo provider.")
        except Exception as e:
            logger.warning(f"Error connecting to OpenAI LLM ({e}). Falling back to demo provider.")

        return await self._fallback.generate_text(prompt, system_prompt, max_tokens, temperature)

    async def generate_structured(self, prompt: str, system_prompt: Optional[str] = None, schema_name: Optional[str] = None, schema: Optional[Any] = None) -> Dict[str, Any]:
        if not self.api_key or settings.DEMO_MODE:
            return await self._fallback.generate_structured(prompt, system_prompt, schema_name, schema)

        sys = system_prompt or "You are an elite film production AI. Return valid JSON only without markdown code blocks."
        text = await self.generate_text(prompt, system_prompt=sys, temperature=0.2)
        # Attempt to parse json
        try:
            # Strip markdown if present
            cleaned = text.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            parsed = json.loads(cleaned.strip())
            if schema is not None and hasattr(schema, "model_validate"):
                return schema.model_validate(parsed).model_dump()
            return parsed
        except Exception as e:
            logger.warning(f"Structured JSON parsing failed ({e}). Falling back to demo provider.")
            return await self._fallback.generate_structured(prompt, system_prompt, schema_name, schema)


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self):
        self.api_key = settings.EMBEDDING_API_KEY or settings.LLM_API_KEY
        self.base_url = settings.LLM_BASE_URL.rstrip("/")
        self.model = settings.EMBEDDING_MODEL
        self._fallback = DemoEmbeddingProvider()

    async def generate_embedding(self, text: str) -> List[float]:
        if not self.api_key or settings.DEMO_MODE:
            return await self._fallback.generate_embedding(text)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "input": text
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(f"{self.base_url}/embeddings", headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    return data["data"][0]["embedding"]
        except Exception as e:
            logger.warning(f"Embedding API failed ({e}). Falling back to demo.")
        return await self._fallback.generate_embedding(text)
