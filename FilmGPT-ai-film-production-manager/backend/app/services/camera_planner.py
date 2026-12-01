import logging
from typing import Any, Dict, List

from pydantic import ValidationError

from app.schemas import ShotListResponse, ShotSchema
from app.services.ai.errors import LLMError
from app.services.ai.factory import get_llm_provider

logger = logging.getLogger(__name__)


class CameraPlanner:
    def __init__(self, rag_context: str = ""):
        self.llm = get_llm_provider()
        self.rag_context = rag_context

    async def plan_shots_for_scene(self, scene_id: str, scene_number: int, heading: str, action: str, characters: List[str]) -> List[ShotSchema]:
        system_prompt = (
            "You are an acclaimed Director of Photography (DoP) and master camera operator. "
            "For each scene, design a coherent shot list that tells the visual story with emotional resonance. "
            "Every shot MUST include an explicit, cinematography-grounded REASON explaining why the lens, angle, and movement serve the dramatic beat."
        )

        char_str = ", ".join(characters) if characters else "Protagonist"
        prompt = f"""Plan 3 to 5 cinematic shots for this scene:

SCENE {scene_number} ({scene_id}): {heading}
CHARACTERS: {char_str}
ACTION: {action}

CINEMATOGRAPHY REFERENCE KNOWLEDGE:
{self.rag_context or "Use 50mm for neutral perspective, slow push-ins to heighten internal realizations, and low angles for dominance."}

Allowed shot types: Extreme Wide, Wide, Medium Wide, Medium, Medium Close-Up, Close-Up, Extreme Close-Up, Over-the-Shoulder, Two Shot, Insert Shot
Allowed camera angles: Eye Level, Low Angle, High Angle, Dutch Angle, Overhead, POV
Allowed movements: Static, Pan, Tilt, Dolly In, Dolly Out, Tracking, Crane, Handheld, Orbit

Return a JSON object with a "shots" array matching the schema. Number shots from 1 in story order."""

        if self.llm.provider_name != "demo":
            try:
                data = await self.llm.generate_structured(
                    prompt,
                    system_prompt=system_prompt,
                    schema_name="ShotListResponse",
                    schema=ShotListResponse,
                )
                shots = self._normalize(data.get("shots", []))
                if shots:
                    return shots
                logger.warning("Camera planner returned no shots for %s; using deterministic fallback.", scene_id)
            except (LLMError, ValidationError, ValueError, TypeError) as err:
                logger.warning("Camera planner LLM call failed for %s (%s); using deterministic fallback.", scene_id, err)
            except Exception as err:  # defensive: never fail the whole pipeline on camera planning
                logger.warning("Unexpected camera planner error for %s (%s); using deterministic fallback.", scene_id, err)

        return self._fallback_shots(char_str, scene_id)

    @staticmethod
    def _normalize(raw_shots: Any) -> List[ShotSchema]:
        if not isinstance(raw_shots, list):
            return []
        shots: List[ShotSchema] = []
        for index, raw in enumerate(raw_shots, start=1):
            try:
                shot = ShotSchema.model_validate(raw)
            except ValidationError:
                continue
            shot.shot_number = index
            shot.id = None
            shots.append(shot)
        return shots

    @staticmethod
    def _fallback_shots(char_str: str, scene_id: str) -> List[ShotSchema]:
        """Deterministic shot list used only when no live provider is configured."""
        return [
            ShotSchema(
                shot_number=1,
                shot_type="Wide",
                framing="Wide Environmental",
                camera_angle="Eye Level",
                camera_movement="Slow Dolly In",
                lens="28mm T2.0",
                composition="Subject positioned frame right, architecture dominating frame left",
                lighting="High contrast chiaroscuro with warm 3200K practical and cool 5600K window rim",
                depth_of_field="Deep (f/5.6)",
                subject=f"{char_str} in the location",
                purpose="Establish spatial geography and emotional isolation",
                reason="A wide lens on a slow forward dolly immerses the audience in the atmosphere while emphasizing the character's scale against the space."
            ),
            ShotSchema(
                shot_number=2,
                shot_type="Medium Close-Up",
                framing="Medium Close-Up",
                camera_angle="Eye Level",
                camera_movement="Static",
                lens="50mm T1.5",
                composition="Rule of thirds, shallow depth-of-field isolating the face",
                lighting="Key light at 45 degrees, soft amber fill, subtle edge kicker",
                depth_of_field="Shallow (f/1.8)",
                subject=f"{char_str}'s emotional reaction",
                purpose="Capture micro-expressions and the character's inner shift",
                reason="An eye-level 50mm prime mimics human eyesight, forging psychological empathy at the scene's emotional turn."
            ),
            ShotSchema(
                shot_number=3,
                shot_type="Insert Shot",
                framing="Extreme Close-Up",
                camera_angle="Overhead",
                camera_movement="Static",
                lens="85mm Macro T2.8",
                composition="Top-down geometric framing on the key prop",
                lighting="Specular overhead spotlight revealing texture",
                depth_of_field="Razor thin (f/2.8)",
                subject=f"Narrative detail in {scene_id}",
                purpose="Direct audience focus onto critical narrative evidence",
                reason="An overhead macro insert creates tactile tension and marks the irreversible story beat."
            ),
            ShotSchema(
                shot_number=4,
                shot_type="Medium",
                framing="Medium",
                camera_angle="Dutch Angle",
                camera_movement="Slow Pan Frame Right",
                lens="35mm T1.4",
                composition="Off-balance canted horizon toward the threat",
                lighting="Hard directional beam slashing through shadow",
                depth_of_field="Moderate (f/2.8)",
                subject=f"{char_str} reacting to an off-screen sound",
                purpose="Induce psychological disquiet and signal external danger",
                reason="A canted Dutch angle visualizes internal instability and warns that the character's safety has been breached."
            )
        ]
