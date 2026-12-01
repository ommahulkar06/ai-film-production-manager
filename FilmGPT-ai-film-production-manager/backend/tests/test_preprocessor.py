import pytest
from app.services.script_preprocessor import ScriptPreprocessor
from app.services.continuity_checker import ContinuityChecker


def test_language_detection():
    english_text = "INT. STUDY - NIGHT\nJohn walks to the door with an envelope."
    hindi_text = "दृश्य १. रवि का अध्ययन कक्ष - रात\nरवि मेज पर बैठता है।"
    marathi_text = "दृश्य १. अभ्यासिका - रात्र\nत्याच्या हातात जुने पत्र आहे. तो विचार करतो."

    assert ScriptPreprocessor.detect_language(english_text) == "en"
    assert ScriptPreprocessor.detect_language(hindi_text) == "hi"
    assert ScriptPreprocessor.detect_language(marathi_text) == "mr"


def test_script_normalization_and_segmentation():
    rough_script = """
INT. OLD HOUSE - NIGHT
Ravi opens the drawer and pulls out a brass lamp and a vintage gun.

EXT. GARDEN - DAY
Ananya is waiting near the car.
"""
    result = ScriptPreprocessor.process(rough_script)

    assert result["detected_language"] == "en"
    assert len(result["segmented_scenes"]) >= 2
    assert "Lamp" in result["extracted_keywords"]["props"] or "Gun" in result["extracted_keywords"]["props"]
    assert "Car" in result["extracted_keywords"]["vehicles"]


def test_continuity_checker():
    scenes = [
        {
            "scene_id": "SC-001",
            "heading": "INT. STUDY - NIGHT",
            "time": "NIGHT",
            "characters": ["Ravi"],
            "wardrobe": ["Blue Shirt"],
            "props": ["The Sealed Letter"]
        },
        {
            "scene_id": "SC-002",
            "heading": "INT. HALLWAY - NIGHT - CONTINUOUS",
            "time": "NIGHT",
            "characters": ["Ravi"],
            "wardrobe": ["Red Jacket"],  # Sudden wardrobe mismatch
            "props": []
        }
    ]

    issues = ContinuityChecker.inspect(scenes)
    assert len(issues) >= 1
    wardrobe_issue = next((i for i in issues if i.category == "Wardrobe"), None)
    assert wardrobe_issue is not None
    assert "Ravi" in wardrobe_issue.issue_text
    assert "Blue Shirt" in wardrobe_issue.issue_text
