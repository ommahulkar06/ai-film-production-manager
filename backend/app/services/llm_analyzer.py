import json
import logging
from typing import Dict, Any, Optional
from pydantic import ValidationError
from app.schemas import StructuredScriptAnalysis
from app.services.ai.errors import LLMError, safe_http_status
from app.services.ai.factory import get_llm_provider
from app.services.script_preprocessor import ScriptPreprocessor

logger = logging.getLogger(__name__)


class BreakdownError(Exception):
    """Raised when a structured breakdown cannot be produced safely."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMAnalyzer:
    def __init__(self):
        self.llm = get_llm_provider()
        self.last_model_used = self.llm.model_name
        self.last_provider = self.llm.provider_name
        self.last_used_fallback = False

    @staticmethod
    def _require_scenes(analysis: StructuredScriptAnalysis) -> StructuredScriptAnalysis:
        if not analysis.scenes:
            raise BreakdownError(
                "The model returned no scenes. No scenes were saved; any previous "
                "breakdown was left untouched.",
                status_code=502,
            )
        return analysis

    async def analyze_script(self, raw_script: str, project_title: str = "Untitled Project") -> StructuredScriptAnalysis:
        if not (raw_script or "").strip():
            raise BreakdownError(
                "Add a screenplay before running the screen breakdown.", status_code=400
            )

        # Preprocessing pass
        preprocessed = ScriptPreprocessor.process(raw_script)
        detected_lang = preprocessed["detected_language"]

        system_prompt = (
            "You are a master Hollywood script breakdown supervisor and film production planner. "
            "Analyze the given screenplay or rough story and generate a complete, exhaustive structured production analysis. "
            "Return valid JSON strictly matching the requested schema. Do not output markdown code blocks."
        )

        prompt = f"""Break down this screenplay into structured JSON for pre-production:

PROJECT TITLE: {project_title}
DETECTED LANGUAGE: {detected_lang}

RAW SCRIPT:
\"\"\"{raw_script}\"\"\"

Generate JSON with the following exact keys:
{{
  "project": {{
    "title": "{project_title}",
    "genre": "Drama / Thriller",
    "language": "{detected_lang}",
    "runtime_minutes": {preprocessed['metadata']['estimated_runtime_minutes']}
  }},
  "characters": [
    {{
      "name": "Character Name",
      "role_type": "Lead / Supporting / Background",
      "description": "Visual and psychological description",
      "age": "Age range",
      "wardrobe_notes": "Wardrobe description",
      "scenes_present": ["SC-001"]
    }}
  ],
  "locations": [
    {{
      "name": "Location Name",
      "int_ext": "INT / EXT",
      "description": "Visual architecture description",
      "scene_count": 1,
      "estimated_cost": 20000.0
    }}
  ],
  "scenes": [
    {{
      "scene_id": "SC-001",
      "scene_number": 1,
      "heading": "INT. STUDY - NIGHT",
      "int_ext": "INT",
      "location": "STUDY",
      "time": "Night",
      "duration_estimate": "2 mins",
      "characters": ["Character Name"],
      "extras": [],
      "props": ["Prop 1"],
      "wardrobe": ["Costume 1"],
      "vehicles": [],
      "lighting_needs": "Lighting description",
      "sound_needs": "Audio description",
      "vfx": "VFX details or None",
      "sfx": "Foley details",
      "makeup": "Makeup details",
      "difficulty": "Low / Medium / High",
      "special_equipment": "Lenses / rig",
      "weather_requirement": "Clear / Rainy",
      "continuity_requirements": "Continuity notes",
      "action_description": "What happens",
      "dialogue_summary": "Dialogue key points"
    }}
  ],
  "props": ["List of all props"],
  "wardrobe": ["List of all wardrobe items"],
  "vehicles": ["List of vehicles or empty"],
  "vfx_requirements": ["List of VFX requirements"],
  "special_requirements": ["Special needs like rain machines, stunt doubles, etc."]
}}"""

        # Demo mode is explicit and deterministic: derive the breakdown from the
        # submitted script itself so no unrelated sample project data leaks in.
        if self.llm.provider_name == "demo":
            self.last_model_used = self.llm.model_name
            self.last_provider = self.llm.provider_name
            self.last_used_fallback = False
            analysis = self._build_deterministic_fallback(preprocessed, project_title)
            return self._require_scenes(analysis)

        try:
            result = await self.llm.generate_structured_result(
                prompt,
                system_prompt=system_prompt,
                schema_name="StructuredScriptAnalysis",
                schema=StructuredScriptAnalysis,
            )
            raw_data = result.data
            self.last_model_used = result.model
            self.last_provider = result.provider
            self.last_used_fallback = result.used_fallback
        except LLMError as err:
            logger.error("Structured analysis call failed (%s): %s", err.category, err)
            detail = (err.provider_detail or str(err) or err.category).strip()[:300]
            raise BreakdownError(
                f"Screen breakdown failed ({err.category}): {detail} "
                "No scenes were invented or saved.",
                status_code=safe_http_status(err),
            ) from err

        # Step 1: Validate against Pydantic schema
        try:
            analysis = StructuredScriptAnalysis.model_validate(raw_data)
            return self._require_scenes(analysis)
        except BreakdownError:
            raise
        except ValidationError as err:
            logger.warning("Initial schema validation failed: %s. Attempting repair.", err)

        # Step 2: Programmatic normalization, then validate again. Live failures are
        # surfaced to the caller instead of being replaced with fabricated scenes.
        repaired = self._repair_payload(raw_data, preprocessed, project_title)
        try:
            analysis = StructuredScriptAnalysis.model_validate(repaired)
            return self._require_scenes(analysis)
        except BreakdownError:
            raise
        except ValidationError as second_err:
            logger.error("Schema repair failed: %s", second_err)
            raise BreakdownError(
                "The model returned a breakdown that did not match the required schema. "
                "No scenes were saved.",
                status_code=502,
            ) from second_err

    def _repair_payload(self, data: Any, preprocessed: Dict[str, Any], project_title: str) -> Dict[str, Any]:
        if not isinstance(data, dict):
            data = {}

        # Ensure project meta exists
        if "project" not in data or not isinstance(data["project"], dict):
            data["project"] = {
                "title": project_title,
                "genre": "Drama",
                "language": preprocessed["detected_language"],
                "runtime_minutes": preprocessed["metadata"]["estimated_runtime_minutes"]
            }
        else:
            data["project"].setdefault("title", project_title)
            data["project"].setdefault("genre", "Drama")
            data["project"].setdefault("language", preprocessed["detected_language"])
            data["project"].setdefault("runtime_minutes", preprocessed["metadata"]["estimated_runtime_minutes"])

        # Ensure arrays are lists
        for key in ["characters", "locations", "scenes", "props", "wardrobe", "vehicles", "vfx_requirements", "special_requirements"]:
            if key not in data or not isinstance(data[key], list):
                data[key] = []

        # Ensure scene items have required fields
        cleaned_scenes = []
        for idx, sc in enumerate(data["scenes"]):
            if not isinstance(sc, dict):
                continue
            sc_num = sc.get("scene_number", idx + 1)
            sc_id = sc.get("scene_id", f"SC-{sc_num:03d}")
            cleaned_scenes.append({
                "scene_id": sc_id,
                "scene_number": sc_num,
                "heading": sc.get("heading", f"INT. LOCATION {sc_num} - DAY"),
                "int_ext": sc.get("int_ext", "INT"),
                "location": sc.get("location", "LOCATION"),
                "time": sc.get("time", "DAY"),
                "duration_estimate": sc.get("duration_estimate", "1 min 30 sec"),
                "characters": sc.get("characters", []),
                "extras": sc.get("extras", []),
                "props": sc.get("props", []),
                "wardrobe": sc.get("wardrobe", []),
                "vehicles": sc.get("vehicles", []),
                "lighting_needs": sc.get("lighting_needs", "Naturalistic lighting"),
                "sound_needs": sc.get("sound_needs", "Ambient sound"),
                "vfx": sc.get("vfx", "None"),
                "sfx": sc.get("sfx", "None"),
                "makeup": sc.get("makeup", "Natural"),
                "difficulty": sc.get("difficulty", "Medium"),
                "special_equipment": sc.get("special_equipment", "Standard 50mm Prime"),
                "weather_requirement": sc.get("weather_requirement", "Interior / Clear"),
                "continuity_requirements": sc.get("continuity_requirements", "Standard continuity"),
                "action_description": sc.get("action_description", ""),
                "dialogue_summary": sc.get("dialogue_summary", "")
            })
        data["scenes"] = cleaned_scenes

        return data

    def _build_deterministic_fallback(self, preprocessed: Dict[str, Any], project_title: str) -> StructuredScriptAnalysis:
        scenes = []
        for s in preprocessed["segmented_scenes"]:
            scenes.append({
                "scene_id": f"SC-{s['scene_number']:03d}",
                "scene_number": s["scene_number"],
                "heading": s["heading"],
                "int_ext": s["int_ext"],
                "location": s["location"],
                "time": s["time"],
                "duration_estimate": "2 min",
                "characters": ["Protagonist"],
                "extras": [],
                "props": preprocessed["extracted_keywords"]["props"][:3],
                "wardrobe": preprocessed["extracted_keywords"]["wardrobe"][:2],
                "vehicles": preprocessed["extracted_keywords"]["vehicles"][:1],
                "lighting_needs": "Low key warm lighting",
                "sound_needs": "Atmospheric sound",
                "vfx": "None",
                "sfx": "None",
                "makeup": "Natural",
                "difficulty": "Medium",
                "special_equipment": "50mm Prime",
                "weather_requirement": "Interior",
                "continuity_requirements": "Maintain wardrobe",
                "action_description": s["raw_text"][:200],
                "dialogue_summary": "Dialogue from script"
            })

        return StructuredScriptAnalysis(
            project={
                "title": project_title,
                "genre": "Drama",
                "language": preprocessed["detected_language"],
                "runtime_minutes": preprocessed["metadata"]["estimated_runtime_minutes"]
            },
            characters=[
                {
                    "name": "Protagonist",
                    "role_type": "Lead",
                    "description": "Main character of the story",
                    "age": "35",
                    "wardrobe_notes": "Everyday attire",
                    "scenes_present": [f"SC-{s['scene_number']:03d}" for s in preprocessed["segmented_scenes"]]
                }
            ],
            locations=[
                {
                    "name": s["location"],
                    "int_ext": s["int_ext"],
                    "description": "Primary dramatic location",
                    "scene_count": 1,
                    "estimated_cost": 15000.0
                }
                for s in preprocessed["segmented_scenes"]
            ],
            scenes=scenes,
            props=preprocessed["extracted_keywords"]["props"],
            wardrobe=preprocessed["extracted_keywords"]["wardrobe"],
            vehicles=preprocessed["extracted_keywords"]["vehicles"],
            vfx_requirements=["Atmospheric haze"],
            special_requirements=[]
        )
