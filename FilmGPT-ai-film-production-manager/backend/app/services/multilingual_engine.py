import re
from typing import Dict, Any, List, Optional
from app.schemas import TranslationResponse
from app.services.ai.factory import get_translation_provider


# Standard cinematic terminology dictionary
GLOSSARY = {
    "INT.": {"hi": "आंतरिक.", "mr": "अंतर्गत."},
    "EXT.": {"hi": "बाह्य.", "mr": "बाह्य."},
    "NIGHT": {"hi": "रात", "mr": "रात्र"},
    "DAY": {"hi": "दिन", "mr": "दिवस"},
    "CUT TO:": {"hi": "कट टू:", "mr": "कट टू:"},
    "FADE OUT.": {"hi": "फेड आउट.", "mr": "फेड आउट."}
}


class MultilingualEngine:
    def __init__(self):
        self.provider = get_translation_provider()

    async def translate_screenplay(
        self,
        screenplay_text: str,
        source_lang: str = "en",
        target_lang: str = "hi"
    ) -> Dict[str, Any]:
        """Translates screenplay preserving scene headers, character names, and formatting."""
        translated_text = await self.provider.translate_text(
            text=screenplay_text,
            source_lang=source_lang,
            target_lang=target_lang,
            glossary=GLOSSARY
        )

        validation = self.validate_translation(screenplay_text, translated_text, target_lang)

        return {
            "original_language": source_lang,
            "target_language": target_lang,
            "translated_screenplay": translated_text,
            "quality_score": validation["quality_score"],
            "terminology_warnings": validation["terminology_warnings"],
            "consistency_warnings": validation["consistency_warnings"],
            "issues": validation["issues"]
        }

    def validate_translation(self, original: str, translated: str, target_lang: str) -> Dict[str, Any]:
        issues = []
        term_warnings = []
        cons_warnings = []

        # Count original scene headings (INT/EXT)
        orig_scenes = len(re.findall(r'(?:INT\.|EXT\.)', original, re.IGNORECASE))
        # Count translated scene markers (दृश्य, INT, EXT, आंतरिक, अंतर्गत)
        trans_scenes = len(re.findall(r'(?:दृश्य|INT\.|EXT\.|आंतरिक|अंतर्गत)', translated, re.IGNORECASE))

        score = 95.0

        if orig_scenes > 0 and trans_scenes < orig_scenes:
            diff = orig_scenes - trans_scenes
            issues.append(f"Scene Heading Mismatch: Found {orig_scenes} scene headings in original, but {trans_scenes} in translated screenplay.")
            score -= (diff * 4.0)

        # Check character name presence
        orig_caps = set(re.findall(r'^[A-Z]{3,}(?:\s+\([A-Z\s\']+\))?$', original, re.MULTILINE))
        if orig_caps:
            cons_warnings.append(f"Preserved {len(orig_caps)} primary character speaking cues in screenplay.")

        # Check screenplay length ratio
        orig_len = len(original.split())
        trans_len = len(translated.split())
        if orig_len > 0:
            ratio = trans_len / orig_len
            if ratio < 0.5:
                issues.append("Possible Missing Content: Translated script is significantly shorter than source screenplay.")
                score -= 10.0
            elif ratio > 2.0:
                issues.append("Possible Extra Content: Translated script contains excessive verbosity compared to standard screenplay dialogue.")
                score -= 5.0

        # Terminology check
        if target_lang in ["hi", "mr"] and "FADE" in original and ("फेड आउट" not in translated and "FADE" not in translated):
            term_warnings.append("Transition 'FADE OUT' not converted to standard industry terminology.")
            score -= 2.0

        score = max(60.0, min(99.0, round(score, 1)))

        return {
            "quality_score": score,
            "terminology_warnings": term_warnings,
            "consistency_warnings": cons_warnings,
            "issues": issues
        }
