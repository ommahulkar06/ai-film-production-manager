from typing import List, Dict, Any
from app.schemas import ShotSchema, StoryboardFrameSchema
from app.services.ai.factory import get_image_provider


class StoryboardGenerator:
    def __init__(self):
        self.image_provider = get_image_provider()

    async def generate_frame(
        self,
        scene_id: str,
        shot: ShotSchema,
        genre: str = "Drama / Thriller",
        aspect_ratio: str = "16:9"
    ) -> Dict[str, Any]:
        prompt = (
            f"Cinematic movie still, {genre.lower()}, scene {scene_id}, shot {shot.shot_number}. "
            f"{shot.shot_type}, {shot.camera_angle}, {shot.framing}. "
            f"Subject: {shot.subject}. Composition: {shot.composition}. Lighting: {shot.lighting}. "
            f"Lens: {shot.lens}, 35mm film grain, anamorphic 2.39:1 aspect ratio, high resolution film production storyboard."
        )

        visual_desc = f"{shot.shot_type} from {shot.camera_angle.lower()} focusing on {shot.subject}. {shot.lighting}."

        image_url = await self.image_provider.generate_storyboard_image(
            prompt=prompt,
            scene_id=scene_id,
            shot_number=shot.shot_number,
            aspect_ratio=aspect_ratio
        )

        return {
            "scene_id": scene_id,
            "shot_id": shot.id or f"shot-{shot.shot_number}",
            "shot_number": shot.shot_number,
            "prompt": prompt,
            "visual_description": visual_desc,
            "camera": f"{shot.lens} • {shot.camera_angle}",
            "angle": shot.camera_angle,
            "lighting": shot.lighting,
            "style": "Cinematic 2.39:1 Anamorphic Still",
            "image_url": image_url,
            "generation_status": "completed"
        }
