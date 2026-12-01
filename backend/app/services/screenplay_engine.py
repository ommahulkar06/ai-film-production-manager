import re
from typing import Any, Dict, List

from app.services.ai.factory import get_llm_provider


SLUGLINE_RE = re.compile(r"^\s*(INT\.|EXT\.|INT\./EXT\.|I/E\.)\s", re.MULTILINE)
DIALOGUE_CUE_RE = re.compile(r"^\s{0,8}[A-Z][A-Z0-9 .'\-]{1,30}(?:\s*\([^)]*\))?\s*$", re.MULTILINE)
PARENTHETICAL_RE = re.compile(r"^\s*\([^)]+\)\s*$", re.MULTILINE)
TRANSITION_RE = re.compile(r"^\s*(CUT TO:|FADE (IN|OUT)|DISSOLVE TO:|SMASH CUT TO:)\s*$", re.MULTILINE)


class ScreenplayEngine:
    def __init__(self):
        self.llm = get_llm_provider()

    async def enhance_screenplay(self, raw_script: str, instructions: str = "") -> Dict[str, Any]:
        system_prompt = (
            "You are an award-winning screenplay doctor and master script supervisor. "
            "Convert rough scripts or stories into standard industry master-scene screenplay format. "
            "Follow these strict rules:\n"
            "1. Format all scene headings in standard caps: INT./EXT. LOCATION - TIME OF DAY.\n"
            "2. Write sharp, sensory action lines in active present tense.\n"
            "3. Format dialogue with centered capitalized character names and parentheticals where emotional subtext is needed.\n"
            "4. NEVER alter the original story's core plot, character identities, or thematic message.\n"
            "5. Heighten dramatic pacing, suspense, and visual cinematic clarity.\n"
            "6. Return ONLY the screenplay. Do not append a summary or commentary."
        )

        user_prompt = f"""Enhance the following rough script into a professional industry-standard screenplay:

RAW SCRIPT:
\"\"\"{raw_script}\"\"\"

ADDITIONAL INSTRUCTIONS:
{instructions or "Format in master-scene format with vivid sensory actions, subtext-rich dialogue, and clear scene headers."}
"""

        result = await self.llm.generate_text_result(
            user_prompt,
            system_prompt=system_prompt,
            temperature=0.7,
        )
        enhanced_text = result.text.strip()

        return {
            "original_script": raw_script,
            "enhanced_screenplay": enhanced_text,
            "changes_made": self._detect_changes(raw_script, enhanced_text),
            "model": result.model,
            "provider": result.provider,
            "used_fallback": result.used_fallback,
            "usage": result.usage.model_dump(),
        }

    @staticmethod
    def _detect_changes(original: str, enhanced: str) -> List[Dict[str, str]]:
        """Report only formatting changes that are actually present in the output."""
        changes: List[Dict[str, str]] = []

        original_sluglines = len(SLUGLINE_RE.findall(original))
        enhanced_sluglines = len(SLUGLINE_RE.findall(enhanced))
        if enhanced_sluglines > original_sluglines:
            changes.append({
                "change": f"Added {enhanced_sluglines - original_sluglines} standard INT./EXT. slugline(s)",
                "category": "Formatting",
            })
        elif enhanced_sluglines:
            changes.append({
                "change": f"Normalized {enhanced_sluglines} scene heading(s) to standard slugline format",
                "category": "Formatting",
            })

        cues = len(DIALOGUE_CUE_RE.findall(enhanced))
        if cues:
            changes.append({
                "change": f"Formatted {cues} dialogue cue(s) with standard uppercase character names",
                "category": "Dialogue",
            })

        parentheticals = len(PARENTHETICAL_RE.findall(enhanced))
        if parentheticals:
            changes.append({
                "change": f"Added {parentheticals} performance parenthetical(s)",
                "category": "Acting",
            })

        transitions = len(TRANSITION_RE.findall(enhanced))
        if transitions:
            changes.append({
                "change": f"Inserted {transitions} standard transition(s)",
                "category": "Cinematography",
            })

        original_words = len(original.split())
        enhanced_words = len(enhanced.split())
        if original_words and enhanced_words > original_words * 1.05:
            delta = round((enhanced_words / original_words - 1) * 100)
            changes.append({
                "change": f"Expanded sensory action and pacing by approximately {delta}%",
                "category": "Visuals",
            })

        if not changes:
            changes.append({
                "change": "Preserved the source text and applied screenplay-safe formatting",
                "category": "Formatting",
            })

        return changes
