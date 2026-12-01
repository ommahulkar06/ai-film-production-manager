from typing import Dict, Optional

from app.services.ai.base import TranslationProvider
from app.services.ai.demo_provider import DemoTranslationProvider
from app.services.ai.factory import get_llm_provider


class LLMTranslationProvider(TranslationProvider):
    """Translate via the configured text LLM while preserving screenplay structure."""

    def __init__(self) -> None:
        self.llm = get_llm_provider()
        self.fallback = DemoTranslationProvider()

    async def translate_text(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        glossary: Optional[Dict[str, str]] = None,
    ) -> str:
        glossary_text = ""
        if glossary:
            glossary_text = "\n".join(f"{source} -> {targets.get(target_lang, source)}" for source, targets in glossary.items())

        system_prompt = (
            "You are a professional screenplay translator. Preserve scene headings, "
            "character cues, parentheticals, and formatting. Do not add commentary."
        )
        prompt = f"""Translate this screenplay from {source_lang} to {target_lang}.

GLOSSARY:
{glossary_text or "Keep industry terms in their standard local form."}

SCREENPLAY:
\"\"\"{text}\"\"\"

Return only the translated screenplay."""

        try:
            result = await self.llm.generate_text_result(prompt, system_prompt=system_prompt, temperature=0.2)
        except Exception:
            return await self.fallback.translate_text(text, source_lang, target_lang, glossary)

        translated = result.text.strip()
        return translated or await self.fallback.translate_text(text, source_lang, target_lang, glossary)
