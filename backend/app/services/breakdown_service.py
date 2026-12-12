"""Screen Breakdown: structured analysis plus transactional persistence."""

from __future__ import annotations

from typing import Any, Dict, Tuple

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Character, Location, Project, Scene, Script
from app.services.llm_analyzer import BreakdownError, LLMAnalyzer


class BreakdownService:
    def __init__(self) -> None:
        self.analyzer = LLMAnalyzer()

    async def run(self, db: AsyncSession, project: Project) -> Tuple[Dict[str, Any], Any]:
        script = (
            await db.execute(
                select(Script)
                .where(Script.project_id == project.id)
                .order_by(Script.created_at.desc())
            )
        ).scalars().first()
        if not script or not (script.raw_content or "").strip():
            raise BreakdownError(
                "Add a screenplay before running the screen breakdown.", status_code=400
            )

        # The analyzer validates the model output and rejects empty scene lists
        # before anything is deleted or persisted.
        analysis = await self.analyzer.analyze_script(script.raw_content, project.title)
        if not analysis.scenes:
            raise BreakdownError(
                "The model returned no scenes. No scenes were saved.", status_code=502
            )

        # Replace the previous breakdown atomically only after the model succeeds.
        try:
            await db.execute(delete(Scene).where(Scene.project_id == project.id))
            await db.execute(delete(Character).where(Character.project_id == project.id))
            await db.execute(delete(Location).where(Location.project_id == project.id))

            seen_locations = set()
            for loc in analysis.locations:
                if loc.name in seen_locations:
                    continue
                seen_locations.add(loc.name)
                db.add(
                    Location(
                        project_id=project.id,
                        name=loc.name,
                        int_ext=loc.int_ext,
                        description=loc.description,
                        scene_count=loc.scene_count,
                        estimated_cost=loc.estimated_cost,
                    )
                )

            seen_characters = set()
            for ch in analysis.characters:
                if ch.name in seen_characters:
                    continue
                seen_characters.add(ch.name)
                db.add(
                    Character(
                        project_id=project.id,
                        name=ch.name,
                        role_type=ch.role_type,
                        description=ch.description,
                        age=ch.age,
                        wardrobe_notes=ch.wardrobe_notes,
                        scenes_present=ch.scenes_present,
                    )
                )

            for index, sc in enumerate(analysis.scenes, start=1):
                db.add(
                    Scene(
                        project_id=project.id,
                        scene_id=sc.scene_id or f"SC-{index:03d}",
                        scene_number=sc.scene_number or index,
                        heading=sc.heading,
                        int_ext=sc.int_ext,
                        location_name=sc.location,
                        time_of_day=sc.time,
                        duration_estimate=sc.duration_estimate,
                        action_description=sc.action_description,
                        dialogue_summary=sc.dialogue_summary,
                        characters=sc.characters,
                        extras=sc.extras,
                        props=sc.props,
                        wardrobe=sc.wardrobe,
                        vehicles=sc.vehicles,
                        lighting_needs=sc.lighting_needs,
                        sound_needs=sc.sound_needs,
                        vfx=sc.vfx,
                        sfx=sc.sfx,
                        makeup=sc.makeup,
                        difficulty=sc.difficulty,
                        special_equipment=sc.special_equipment,
                        weather=sc.weather_requirement,
                        continuity_requirements=sc.continuity_requirements,
                        order_index=index,
                    )
                )

            # A new breakdown invalidates readiness until the pack is rebuilt.
            project.status = "draft"
            project.production_readiness = 0.0
            await db.commit()
        except BreakdownError:
            await db.rollback()
            raise
        except Exception as exc:
            await db.rollback()
            raise BreakdownError(
                "The screen breakdown could not be saved. Any previous scenes were preserved.",
                status_code=500,
            ) from exc

        scenes = (
            await db.execute(
                select(Scene).where(Scene.project_id == project.id).order_by(Scene.scene_number)
            )
        ).scalars().all()

        return {
            "scene_count": len(scenes),
            "character_count": len(seen_characters),
            "location_count": len(seen_locations),
            "model_used": self.analyzer.last_model_used or self.analyzer.llm.model_name,
            "provider": self.analyzer.last_provider or self.analyzer.llm.provider_name,
            "used_fallback": self.analyzer.last_used_fallback,
            "demo_mode": self.analyzer.llm.provider_name == "demo",
        }, scenes
