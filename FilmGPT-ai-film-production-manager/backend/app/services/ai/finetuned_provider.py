import json
import logging
from typing import Dict, Any, List, Optional
import httpx
from app.core.config import settings
from app.services.ai.base import LLMProvider
from app.services.ai.openai_provider import OpenAICompatibleLLMProvider

logger = logging.getLogger(__name__)


class FineTunedLLMProvider(LLMProvider):
    def __init__(self):
        self.enabled = settings.FINETUNED_MODEL_ENABLED
        self.model = settings.FINETUNED_MODEL_NAME
        self.base_url = settings.FINETUNED_MODEL_BASE_URL.rstrip("/")
        self.api_key = settings.FINETUNED_MODEL_API_KEY
        self.fallback = OpenAICompatibleLLMProvider()

    @property
    def model_name(self) -> str:
        if self.enabled and self.base_url:
            return f"{self.model} (Fine-Tuned Screenplay Specialist)"
        return self.fallback.model_name

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        if not self.enabled or not self.base_url:
            return await self.fallback.generate_text(prompt, system_prompt, max_tokens, temperature)

        headers = {
            "Authorization": f"Bearer {self.api_key}" if self.api_key else "",
            "Content-Type": "application/json"
        }
        # Supports vLLM, HuggingFace Inference Endpoints, and OpenAI-compatible serving
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt or "You are a fine-tuned film screenplay and pre-production engine."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                res = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    return data["choices"][0]["message"]["content"]
                logger.warning(f"Fine-tuned endpoint returned status {res.status_code}. Fallback triggered.")
        except Exception as e:
            logger.warning(f"Fine-tuned endpoint connection failed ({e}). Fallback triggered.")

        return await self.fallback.generate_text(prompt, system_prompt, max_tokens, temperature)

    async def generate_structured(self, prompt: str, system_prompt: Optional[str] = None, schema_name: Optional[str] = None, schema: Optional[Any] = None) -> Dict[str, Any]:
        if not self.enabled or not self.base_url:
            return await self.fallback.generate_structured(prompt, system_prompt, schema_name, schema)

        try:
            text = await self.generate_text(prompt, system_prompt=system_prompt, temperature=0.1)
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
            logger.warning(f"Fine-tuned structured parsing failed ({e}). Fallback triggered.")
            return await self.fallback.generate_structured(prompt, system_prompt, schema_name, schema)
