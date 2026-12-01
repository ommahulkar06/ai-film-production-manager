
import re
from typing import Dict, Any, List, Tuple


class ScriptPreprocessor:
    @staticmethod
    def detect_language(text: str) -> str:
        # Check for Devanagari script (Hindi / Marathi)
        devanagari_chars = len(re.findall(r'[\u0900-\u097F]', text))
        total_alpha = len(re.findall(r'[a-zA-Z\u0900-\u097F]', text)) or 1

        ratio = devanagari_chars / total_alpha
        if ratio > 0.3:
            # Check Marathi specific morphemes or words
            marathi_markers = ["आहे", "होता", "झाला", "नाही", "कसा", "त्याच्या", "माझा", "रात्र", "अभ्यासिका"]
            if any(marker in text for marker in marathi_markers):
                return "mr"
            return "hi"
        return "en"

    @staticmethod
    def normalize_text(text: str) -> str:
        # Standardize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        # Remove trailing whitespace from lines
        lines = [line.strip() for line in text.split("\n")]
        # Collapse multiple empty lines into maximum two
        cleaned_lines = []
        empty_count = 0
        for line in lines:
            if not line:
                empty_count += 1
                if empty_count <= 2:
                    cleaned_lines.append("")
            else:
                empty_count = 0
                cleaned_lines.append(line)
        return "\n".join(cleaned_lines).strip()

    @staticmethod
    def extract_metadata(text: str) -> Dict[str, Any]:
        words = len(text.split())
        # Rule of thumb: standard screenplay 1 page ~ 55 lines ~ 1 minute ~ 160 words
        estimated_runtime = max(1, round(words / 160))
        return {
            "word_count": words,
            "character_count": len(text),
            "estimated_runtime_minutes": estimated_runtime
        }

    @classmethod
    def segment_scenes(cls, text: str) -> List[Dict[str, Any]]:
        # Scene heading patterns: INT, EXT, INT./EXT, I/E, SCENE, दृश्य strictly on single line
        heading_pattern = re.compile(
            r'^[ \t]*(?:(?:\d+[\.\s]+)?(?:INT\.|EXT\.|INT/EXT\.|I/E\.|SCENE\s+\d+|दृश्य\s+\d+)[^\n\r]*)',
            re.MULTILINE | re.IGNORECASE
        )

        matches = list(heading_pattern.finditer(text))
        scenes = []

        if not matches:
            # Rough script with no standard headings; treat whole text as Scene 1
            return [{
                "scene_number": 1,
                "heading": "INT. LOCATION - DAY",
                "raw_text": text,
                "int_ext": "INT",
                "location": "LOCATION",
                "time": "DAY"
            }]

        for idx, match in enumerate(matches):
            start = match.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
            heading = match.group().strip()
            scene_body = text[start:end].strip()

            # Parse INT/EXT, location, time
            int_ext = "INT"
            if "EXT" in heading.upper() or "बाह्य" in heading:
                int_ext = "EXT"
            elif "INT/EXT" in heading.upper() or "I/E" in heading.upper():
                int_ext = "INT/EXT"

            # Parse time of day
            time_of_day = "DAY"
            for t in ["NIGHT", "DAY", "DAWN", "DUSK", "EVENING", "MORNING", "रात", "दिवस", "सकाळ", "संध्याकाळ"]:
                if t in heading.upper():
                    time_of_day = t
                    break

            # Parse location
            location = heading
            for prefix in ["INT.", "EXT.", "INT/EXT.", "I/E.", "SCENE"]:
                location = re.sub(re.escape(prefix), "", location, flags=re.IGNORECASE)
            location = location.split("-")[0].strip() or "STUDIO"

            scenes.append({
                "scene_number": idx + 1,
                "heading": heading,
                "raw_text": scene_body,
                "int_ext": int_ext,
                "location": location,
                "time": time_of_day
            })

        return scenes

    @classmethod
    def extract_production_keywords(cls, text: str) -> Dict[str, List[str]]:
        props = set()
        wardrobe = set()
        vehicles = set()

        prop_keywords = [
            "letter", "envelope", "gun", "knife", "phone", "mobile", "glass", "bottle",
            "bag", "briefcase", "compass", "lamp", "watch", "camera", "flashlight",
            "photograph", "key", "book", "pen", "wallet", "पत्रा", "लिफाफा", "बंदूक", "फोन"
        ]
        wardrobe_keywords = [
            "shirt", "coat", "trench coat", "dress", "sari", "kurta", "jacket", "shoes",
            "hat", "fedora", "glasses", "spectacles", "gloves", "scarf", "कुर्ता", "कोट"
        ]
        vehicle_keywords = [
            "car", "sedan", "taxi", "bike", "motorcycle", "truck", "van", "jeep", "कार", "गाडी"
        ]

        text_lower = text.lower()
        for kw in prop_keywords:
            if re.search(rf'\b{kw}\b', text_lower):
                props.add(kw.title())
        for kw in wardrobe_keywords:
            if re.search(rf'\b{kw}\b', text_lower):
                wardrobe.add(kw.title())
        for kw in vehicle_keywords:
            if re.search(rf'\b{kw}\b', text_lower):
                vehicles.add(kw.title())

        return {
            "props": sorted(list(props)),
            "wardrobe": sorted(list(wardrobe)),
            "vehicles": sorted(list(vehicles))
        }

    @classmethod
    def process(cls, text: str) -> Dict[str, Any]:
        normalized = cls.normalize_text(text)
        language = cls.detect_language(normalized)
        metadata = cls.extract_metadata(normalized)
        scenes = cls.segment_scenes(normalized)
        keywords = cls.extract_production_keywords(normalized)

        return {
            "normalized_text": normalized,
            "detected_language": language,
            "metadata": metadata,
            "segmented_scenes": scenes,
            "extracted_keywords": keywords
        }
