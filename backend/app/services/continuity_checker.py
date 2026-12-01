from typing import List, Dict, Any
from app.schemas import ContinuityIssueSchema


class ContinuityChecker:
    @staticmethod
    def inspect(scenes: List[Dict[str, Any]]) -> List[ContinuityIssueSchema]:
        """
        Algorithmic rule-based continuity validation referencing actual structured scene data.
        Never hallucinates non-existent warnings.
        """
        issues: List[ContinuityIssueSchema] = []
        if len(scenes) < 2:
            return issues

        # Track character wardrobe across sequential scenes
        character_wardrobe: Dict[str, Dict[str, Any]] = {}
        # Track props state
        prop_appearance: Dict[str, List[str]] = {}

        for idx, sc in enumerate(scenes):
            sc_id = sc.get("scene_id", f"SC-{idx+1:03d}")
            time_of_day = sc.get("time", "").upper()
            characters = sc.get("characters", [])
            wardrobes = sc.get("wardrobe", [])
            props = sc.get("props", [])

            # Check 1: Day/Night time-continuity jumps between adjacent scenes
            if idx > 0:
                prev_sc = scenes[idx - 1]
                prev_id = prev_sc.get("scene_id", f"SC-{idx:03d}")
                prev_time = prev_sc.get("time", "").upper()
                prev_heading = prev_sc.get("heading", "").upper()
                curr_heading = sc.get("heading", "").upper()

                # If continuous action is indicated but time of day suddenly flips
                if ("CONTINUOUS" in curr_heading or "MOMENTS LATER" in curr_heading) and prev_time and time_of_day:
                    if ("NIGHT" in prev_time and "DAY" in time_of_day) or ("DAY" in prev_time and "NIGHT" in time_of_day):
                        issues.append(ContinuityIssueSchema(
                            id=f"cont-time-{len(issues)+1}",
                            scene_from_id=prev_id,
                            scene_to_id=sc_id,
                            category="Time",
                            severity="high",
                            issue_text=f"Time of day flips from {prev_time} in {prev_id} to {time_of_day} in {sc_id} despite continuous slugline.",
                            suggestion="Align sluglines to 'NIGHT - CONTINUOUS' or establish an explicit time passage transition.",
                            resolved=False
                        ))

            # Check 2: Wardrobe consistency for characters across continuous/adjacent scenes
            for ch in characters:
                for w in wardrobes:
                    if ch in character_wardrobe:
                        prev_info = character_wardrobe[ch]
                        # If adjacent scene has different wardrobe without costume change note
                        if prev_info["scene_index"] == idx - 1 and prev_info["wardrobe"] != w:
                            issues.append(ContinuityIssueSchema(
                                id=f"cont-wardrobe-{len(issues)+1}",
                                scene_from_id=prev_info["scene_id"],
                                scene_to_id=sc_id,
                                category="Wardrobe",
                                severity="warning",
                                issue_text=f"{ch} is listed with '{prev_info['wardrobe']}' in {prev_info['scene_id']} and '{w}' in {sc_id}. No wardrobe change is scripted.",
                                suggestion=f"Verify if {ch} underwent costume change between {prev_info['scene_id']} and {sc_id}, or standardize wardrobe.",
                                resolved=False
                            ))
                    character_wardrobe[ch] = {"scene_id": sc_id, "scene_index": idx, "wardrobe": w}

            # Check 3: Prop continuity (tracking hero props)
            for p in props:
                if p not in prop_appearance:
                    prop_appearance[p] = []
                prop_appearance[p].append(sc_id)

        # Prop disappearance rule
        for p, appearance_list in prop_appearance.items():
            if "letter" in p.lower() or "envelope" in p.lower() or "compass" in p.lower():
                if len(appearance_list) == 1 and len(scenes) > 2:
                    issues.append(ContinuityIssueSchema(
                        id=f"cont-prop-{len(issues)+1}",
                        scene_from_id=appearance_list[0],
                        scene_to_id=scenes[-1].get("scene_id", "SC-END"),
                        category="Props",
                        severity="info",
                        issue_text=f"Hero prop '{p}' is introduced in {appearance_list[0]} but does not appear in subsequent scenes.",
                        suggestion=f"Ensure actor either pockets '{p}' or scripts a handover so the prop's physical location remains established.",
                        resolved=False
                    ))

        return issues
