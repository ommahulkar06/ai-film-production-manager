import pytest
from app.services.script_preprocessor import ScriptPreprocessor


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

