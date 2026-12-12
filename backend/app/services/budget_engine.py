from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Any, Tuple
from app.schemas import BudgetItemSchema, BudgetResponse

TWOPLACES = Decimal("0.01")


def _money(value: Any) -> float:
    """Round a numeric value to two decimal places using decimal arithmetic."""
    try:
        return float(Decimal(str(value or 0)).quantize(TWOPLACES, rounding=ROUND_HALF_UP))
    except Exception:
        return 0.0


class BudgetEngine:
    # Baseline daily rates in INR ₹ (Tier: Recommended)
    DEFAULT_DAILY_RATES = {
        "lead_actor": 25000.0,
        "supporting_actor": 12000.0,
        "dop": 30000.0,
        "assistant_director": 10000.0,
        "sound_recordist": 15000.0,
        "gaffer": 8000.0,
        "art_director": 12000.0,
        "wardrobe_stylist": 9000.0,
        "makeup_artist": 8000.0,
        "production_assistant": 4000.0,
        "camera_package": 20000.0,
        "lighting_grip_kit": 18000.0,
        "sound_kit": 6000.0,
        "location_day": 25000.0,
        "generator_fuel": 6000.0,
        "catering_per_head": 850.0,
        "unit_transport": 12000.0,
        "post_editing_fixed": 65000.0,
        "post_color_grading_fixed": 45000.0,
        "post_sound_design_mix_fixed": 50000.0,
        "music_score_fixed": 35000.0,
        "production_insurance": 20000.0,
        "marketing_festival_entry": 25000.0,
        "props_contingency_fixed": 15000.0
    }

    @classmethod
    def calculate_budget(
        cls,
        shooting_days: int,
        lead_actors_count: int,
        supporting_actors_count: int,
        locations_count: int,
        crew_headcount: int = 14,
        contingency_percentage: float = 10.0,
        currency: str = "INR",
        currency_symbol: str = "₹"
    ) -> Dict[str, Any]:
        """
        DETERMINISTIC PYTHON ARITHMETIC ENGINE.
        No LLM hallucinations for math or sums.
        """
        shooting_days = max(1, shooting_days)
        lead_actors_count = max(1, lead_actors_count)
        supporting_actors_count = max(0, supporting_actors_count)
        locations_count = max(1, locations_count)

        rates = cls.DEFAULT_DAILY_RATES
        items: List[BudgetItemSchema] = []

        # 1. Cast
        lead_actor_cost = lead_actors_count * rates["lead_actor"] * shooting_days
        items.append(BudgetItemSchema(
            category="Actors",
            item_name=f"Lead Actors ({lead_actors_count} principal talent)",
            quantity=float(lead_actors_count * shooting_days),
            unit="actor-days",
            unit_rate=rates["lead_actor"],
            total_cost=lead_actor_cost,
            notes=f"{lead_actors_count} lead(s) for {shooting_days} shooting days"
        ))

        if supporting_actors_count > 0:
            supp_actor_cost = supporting_actors_count * rates["supporting_actor"] * max(1, shooting_days - 1)
            items.append(BudgetItemSchema(
                category="Actors",
                item_name=f"Supporting Cast ({supporting_actors_count} roles)",
                quantity=float(supporting_actors_count * max(1, shooting_days - 1)),
                unit="actor-days",
                unit_rate=rates["supporting_actor"],
                total_cost=supp_actor_cost,
                notes="Supporting characters on set for featured scenes"
            ))

        # 2. Key Crew
        dop_cost = rates["dop"] * shooting_days
        items.append(BudgetItemSchema(
            category="Crew",
            item_name="Director of Photography (DoP)",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["dop"],
            total_cost=dop_cost,
            notes="Senior cinematographer supervising lighting & camera unit"
        ))

        ad_cost = rates["assistant_director"] * shooting_days
        items.append(BudgetItemSchema(
            category="Crew",
            item_name="First Assistant Director (1st AD)",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["assistant_director"],
            total_cost=ad_cost,
            notes="Call sheets, set pacing, and schedule enforcement"
        ))

        sound_crew_cost = rates["sound_recordist"] * shooting_days
        items.append(BudgetItemSchema(
            category="Audio",
            item_name="Sound Recordist & Boom Operator",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["sound_recordist"],
            total_cost=sound_crew_cost,
            notes="Sync sound capture with 32-bit float backup"
        ))

        gaffer_cost = rates["gaffer"] * shooting_days
        items.append(BudgetItemSchema(
            category="Lighting",
            item_name="Gaffer & Lighting Grip Technicians",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["gaffer"],
            total_cost=gaffer_cost,
            notes="Electrical and shadow shaping management"
        ))

        # 3. Equipment Rentals
        camera_cost = rates["camera_package"] * shooting_days
        items.append(BudgetItemSchema(
            category="Camera",
            item_name="Cinema Camera Package (Sony FX6 / Cine Primes)",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["camera_package"],
            total_cost=camera_cost,
            notes="Body, matte box, V-mount batteries, tripod, wireless monitor"
        ))

        lighting_cost = rates["lighting_grip_kit"] * shooting_days
        items.append(BudgetItemSchema(
            category="Lighting",
            item_name="Lighting & Grip Truck (Skypanels, Fresnels, C-Stands)",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["lighting_grip_kit"],
            total_cost=lighting_cost,
            notes="Complete mobile fixture kit and diffusions"
        ))

        # 4. Locations & Logistics
        loc_cost = rates["location_day"] * shooting_days
        items.append(BudgetItemSchema(
            category="Location",
            item_name=f"Location Rentals ({locations_count} filming sites)",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["location_day"],
            total_cost=loc_cost,
            notes="Permits, location fee, and site security"
        ))

        catering_cost = crew_headcount * rates["catering_per_head"] * shooting_days
        items.append(BudgetItemSchema(
            category="Food/Catering",
            item_name=f"Unit Catering & Craft Services ({crew_headcount} crew & cast)",
            quantity=float(crew_headcount * shooting_days),
            unit="meals",
            unit_rate=rates["catering_per_head"],
            total_cost=catering_cost,
            notes="Hot breakfast, lunch, and continuous on-set craft services"
        ))

        transport_cost = rates["unit_transport"] * shooting_days
        items.append(BudgetItemSchema(
            category="Transport",
            item_name="Unit Transport & Equipment Vans",
            quantity=float(shooting_days),
            unit="days",
            unit_rate=rates["unit_transport"],
            total_cost=transport_cost,
            notes="Cast cars and equipment van transit between sites"
        ))

        # 5. Art, Props & Wardrobe
        props_cost = rates["props_contingency_fixed"]
        items.append(BudgetItemSchema(
            category="Props",
            item_name="Hero Props, Letter Fabrication & Dressing",
            quantity=1.0,
            unit="fixed",
            unit_rate=props_cost,
            total_cost=props_cost,
            notes="Prop acquisition, wax seals, antique letter opener, dressing"
        ))

        # 6. Post-Production
        items.append(BudgetItemSchema(
            category="Post-production",
            item_name="Picture Editing (Offline assembly & lock)",
            quantity=1.0,
            unit="fixed",
            unit_rate=rates["post_editing_fixed"],
            total_cost=rates["post_editing_fixed"],
            notes="3 editorial weeks including director's cut"
        ))

        items.append(BudgetItemSchema(
            category="Color Grading",
            item_name="DaVinci Resolve 4K Color Grading",
            quantity=1.0,
            unit="fixed",
            unit_rate=rates["post_color_grading_fixed"],
            total_cost=rates["post_color_grading_fixed"],
            notes="Atmospheric low-key noir palette and print simulation"
        ))

        items.append(BudgetItemSchema(
            category="Sound Design",
            item_name="5.1 Surround Sound Design & Final Mix",
            quantity=1.0,
            unit="fixed",
            unit_rate=rates["post_sound_design_mix_fixed"],
            total_cost=rates["post_sound_design_mix_fixed"],
            notes="Foley recording, storm ambience, and Dolby mastering"
        ))

        items.append(BudgetItemSchema(
            category="Music",
            item_name="Original Score & Musical Licensing",
            quantity=1.0,
            unit="fixed",
            unit_rate=rates["music_score_fixed"],
            total_cost=rates["music_score_fixed"],
            notes="Acoustic cello & strings with atmospheric synth beds"
        ))

        # 7. Insurance & Legal
        items.append(BudgetItemSchema(
            category="Insurance",
            item_name="Production & Public Liability Insurance",
            quantity=1.0,
            unit="fixed",
            unit_rate=rates["production_insurance"],
            total_cost=rates["production_insurance"],
            notes="Equipment transit & third party property liability"
        ))

        # Subtotal calculation (Decimal, two-decimal rounding).
        for item in items:
            item.total_cost = _money(item.total_cost)
        subtotal = sum(
            (Decimal(str(item.total_cost)) for item in items), Decimal("0.00")
        ).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        contingency_amount = (
            subtotal * Decimal(str(contingency_percentage)) / Decimal("100")
        ).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        total_budget = (subtotal + contingency_amount).quantize(
            TWOPLACES, rounding=ROUND_HALF_UP
        )

        # Low and High budget variance
        low_budget = (total_budget * Decimal("0.78")).quantize(
            TWOPLACES, rounding=ROUND_HALF_UP
        )  # Guerilla / leaner crew
        high_budget = (total_budget * Decimal("1.35")).quantize(
            TWOPLACES, rounding=ROUND_HALF_UP
        )  # High-end studio / anamorphic package

        assumptions = [
            f"Calculated for a total of {shooting_days} principal photography shooting days.",
            f"Based on {lead_actors_count} lead actor(s) and {locations_count} distinct filming locations.",
            f"Crew headcount planned at {crew_headcount} members with daily catering allowance.",
            f"Includes a safety contingency buffer of {contingency_percentage:.1f}%.",
            "Post-production budgeted for full 4K cinema master and 5.1 surround mix.",
            "All rates normalized to standard Indian film industry indie benchmarks."
        ]

        return {
            "currency": currency,
            "currency_symbol": currency_symbol,
            "subtotal": float(subtotal),
            "contingency_percentage": contingency_percentage,
            "contingency_amount": float(contingency_amount),
            "total_budget": float(total_budget),
            "low_budget": float(low_budget),
            "high_budget": float(high_budget),
            "assumptions": assumptions,
            "items": [item.model_dump() for item in items]
        }
