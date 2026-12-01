from typing import List, Dict, Any, Tuple
from app.schemas import (
    ScheduleDaySchema,
    CastMemberSchema,
    CrewMemberSchema,
    EquipmentSchema,
    OptimizationRecommendationSchema
)


class ProductionPlanner:
    @staticmethod
    def generate_schedule(scenes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Algorithmic schedule optimization:
        Groups scenes by location to minimize company moves and equipment teardowns.
        """
        if not scenes:
            return {"total_shooting_days": 1, "days": [], "optimization_notes": "No scenes provided."}

        # Group scenes by location
        location_groups: Dict[str, List[Dict[str, Any]]] = {}
        for sc in scenes:
            loc = sc.get("location", "Studio Stage")
            if loc not in location_groups:
                location_groups[loc] = []
            location_groups[loc].append(sc)

        days: List[ScheduleDaySchema] = []
        day_counter = 1

        for loc_name, loc_scenes in location_groups.items():
            # Chunk scenes into blocks of max 2-3 scenes per shooting day (~10-12 hours)
            chunk_size = 2
            for i in range(0, len(loc_scenes), chunk_size):
                batch = loc_scenes[i:i + chunk_size]
                scene_ids = [s.get("scene_id", f"SC-{s.get('scene_number', 1):03d}") for s in batch]
                
                # Collect distinct characters across batch
                all_chars = set()
                for s in batch:
                    for c in s.get("characters", []):
                        all_chars.add(c)
                
                # Summarize equipment
                equip = set()
                for s in batch:
                    if s.get("special_equipment"):
                        equip.add(s["special_equipment"])
                equip_str = ", ".join(list(equip)[:3]) if equip else "Standard Camera & Lighting Package"

                days.append(ScheduleDaySchema(
                    day_number=day_counter,
                    date_label=f"Day {day_counter} — Principal Photography",
                    location_name=loc_name,
                    scene_ids=scene_ids,
                    character_names=sorted(list(all_chars)),
                    equipment_summary=equip_str,
                    estimated_hours=9.5,
                    notes=f"Shooting {len(scene_ids)} scene(s) at {loc_name}. Minimized company moves."
                ))
                day_counter += 1

        return {
            "total_shooting_days": len(days),
            "optimization_notes": (
                "Shooting schedule clustered strictly by location to eliminate company moves mid-day, "
                "reducing equipment reset turnaround and travel expenses."
            ),
            "days": [d.model_dump() for d in days]
        }

    @staticmethod
    def plan_cast_and_crew(characters: List[Dict[str, Any]], shooting_days: int) -> Tuple[List[CastMemberSchema], List[CrewMemberSchema]]:
        cast = []
        for ch in characters:
            scenes = ch.get("scenes_present", [])
            req_days = max(1, min(shooting_days, len(scenes) if scenes else 2))
            cast.append(CastMemberSchema(
                character_name=ch.get("name", "Character"),
                role_type=ch.get("role_type", "Lead"),
                actor_suggested=ch.get("name", "Actor") + " (Casting Call)",
                shooting_days=req_days,
                notes=f"Appears in {len(scenes)} scene(s). Wardrobe: {ch.get('wardrobe_notes', 'Standard')}"
            ))

        crew = [
            CrewMemberSchema(department="Direction", role="Director", days_required=shooting_days, notes="Vision, actors, blocking"),
            CrewMemberSchema(department="Direction", role="1st Assistant Director (1st AD)", days_required=shooting_days, notes="Call sheets and set pace"),
            CrewMemberSchema(department="Camera", role="Director of Photography (DoP)", days_required=shooting_days, notes="Lighting and composition"),
            CrewMemberSchema(department="Camera", role="1st AC / Focus Puller", days_required=shooting_days, notes="Wireless follow focus"),
            CrewMemberSchema(department="Grip & Electric", role="Gaffer", days_required=shooting_days, notes="Power & fixtures"),
            CrewMemberSchema(department="Grip & Electric", role="Key Grip", days_required=shooting_days, notes="Dolly, rigging, diffusions"),
            CrewMemberSchema(department="Sound", role="Sound Recordist", days_required=shooting_days, notes="Boom and wireless lavaliers"),
            CrewMemberSchema(department="Art & Production", role="Art Director / Prop Master", days_required=shooting_days, notes="Hero props & set dressing"),
            CrewMemberSchema(department="Costume & Makeup", role="Wardrobe Stylist & Hair/Makeup", days_required=shooting_days, notes="Talent continuity"),
            CrewMemberSchema(department="Production", role="Line Producer / Production Manager", days_required=shooting_days + 2, notes="Logistics and budgeting")
        ]

        return cast, crew

    @staticmethod
    def generate_equipment_list(scenes: List[Dict[str, Any]]) -> List[EquipmentSchema]:
        return [
            EquipmentSchema(category="Camera", item_name="Sony FX6 Full-Frame Cinema Camera Kit", quantity=1, daily_rate=12000.0, notes="4K 10-bit 4:2:2 DCI recording"),
            EquipmentSchema(category="Lenses", item_name="Sony G-Master Cinema Prime Set (24mm, 35mm, 50mm, 85mm)", quantity=1, daily_rate=9000.0, notes="High optical resolution T1.4"),
            EquipmentSchema(category="Camera Support", item_name="Sachtler Flowtech 75 Tripod & Dana Dolly 4ft Slider", quantity=1, daily_rate=4500.0, notes="Smooth tracking and pushes"),
            EquipmentSchema(category="Gimbal", item_name="DJI Ronin RS3 Pro Gimbal System", quantity=1, daily_rate=3500.0, notes="Corridor chase and moving camera shots"),
            EquipmentSchema(category="Lighting", item_name="Aputure 600d Pro Daylight LED + Light Dome 150", quantity=2, daily_rate=7000.0, notes="Simulating exterior moonlight & rain backlights"),
            EquipmentSchema(category="Lighting", item_name="Aputure 300x Bi-Color LED + Lantern Softbox", quantity=2, daily_rate=4500.0, notes="Warm tungsten interior key and desk lamp boost"),
            EquipmentSchema(category="Audio", item_name="Sound Devices 833 8-Channel Recorder & Mixer", quantity=1, daily_rate=6000.0, notes="32-bit float internal recording"),
            EquipmentSchema(category="Audio", item_name="Sennheiser MKH 416 Shotgun Mic & K-Tek Boom Pole", quantity=1, daily_rate=3000.0, notes="Primary dialogue capture"),
            EquipmentSchema(category="Monitoring", item_name="SmallHD 7-inch Wireless Director's Monitor Cage", quantity=1, daily_rate=4000.0, notes="Zero latency wireless video link"),
            EquipmentSchema(category="Power & Media", item_name="FXlion V-Mount Batteries (190Wh x 6) & Fast Dual Chargers", quantity=6, daily_rate=2500.0, notes="All-day continuous power")
        ]

    @staticmethod
    def generate_optimizations(scenes: List[Dict[str, Any]], total_budget: float) -> List[OptimizationRecommendationSchema]:
        # Algorithmic detection of location clustering
        loc_counts: Dict[str, int] = {}
        for s in scenes:
            loc = s.get("location", "Studio")
            loc_counts[loc] = loc_counts.get(loc, 0) + 1

        recommendations = []
        # Check if multiple scenes share location
        for loc, count in loc_counts.items():
            if count >= 2:
                recommendations.append(OptimizationRecommendationSchema(
                    id=f"opt-loc-{len(recommendations)+1}",
                    category="Location & Schedule",
                    current_plan=f"Shooting {count} scenes at '{loc}' across fragmented schedule slots.",
                    suggested_plan=f"Batch all {count} scenes at '{loc}' into continuous back-to-back blocks.",
                    potential_savings="₹35,000 / 1 Company Relocation",
                    reason=f"Eliminates duplicate equipment truck loading, lighting resets, and location security re-permitting."
                ))
                break

        # Equipment optimization
        recommendations.append(OptimizationRecommendationSchema(
            id=f"opt-equip-2",
            category="Equipment Package",
            current_plan="Renting specialized anamorphic lenses and heavy crane for a single exterior scene.",
            suggested_plan="Utilize spherical G-Master primes with 2.39:1 crop framing and Dana Dolly slider.",
            potential_savings="₹40,000 across 3 days",
            reason="Achieves equivalent widescreen cinematic aesthetic while reducing camera prep time and rental cost by 45%."
        ))

        # Crew consolidation optimization
        recommendations.append(OptimizationRecommendationSchema(
            id=f"opt-crew-3",
            category="Crew Scheduling",
            current_plan="Booking full sound crew and catering on initial technical scout day.",
            suggested_plan="Limit tech scout to Director, DoP, and Line Producer only.",
            potential_savings="₹22,000",
            reason="Avoids paying idle day rates to department technicians who do not have operational tasks on scout days."
        ))

        return recommendations
