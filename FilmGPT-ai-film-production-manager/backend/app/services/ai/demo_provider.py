import json
import base64
import urllib.parse
from typing import Dict, Any, List, Optional
from app.services.ai.base import (
    LLMProvider,
    EmbeddingProvider,
    ImageGenerationProvider,
    SpeechToTextProvider,
    TranslationProvider
)


class DemoLLMProvider(LLMProvider):
    @property
    def model_name(self) -> str:
        return "FilmGen-Llama3-Screenplay-Demo"

    @property
    def provider_name(self) -> str:
        return "demo"

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, max_tokens: int = 4096, temperature: float = 0.7) -> str:
        if "screenplay" in prompt.lower() or "enhance" in prompt.lower():
            return """INT. OLD COLONIAL BUNGALOW - STUDY - NIGHT

Rain lashes against the bay windows. Lightning flashes, casting long, fractured shadows across bookshelves laden with yellowed manuscripts.

RAVI (42, disheveled linen shirt, sunken eyes) sits at an antique mahogany desk. A single brass table lamp hums softly, carving warm tungsten out of the surrounding darkness.

His trembling fingers reach for a battered brass opener. He slits open a wax-sealed envelope: THE LAST LETTER.

RAVI
(whispering to himself)
You swore you burned it, Ananya.

He unfolds the parchment. His eyes dart frantically across the handwritten lines. A photograph slips out—face down onto the blotter.

RAVI (CONT'D)
(breath caught)
Ten years... and you still kept the coordinates.

A sudden FLOORBOARD CREAKS outside in the corridor. Ravi freezes. The grandfather clock ticks with deafening precision: ONE... TWO... THREE.

EXT. RAIN-SWEPT VERANDA - NIGHT - CONTINUOUS

Through the fogged glass, a SILHOUETTED FIGURE in a drenched dark trench coat watches the study window. Rain streams off the brim of their hat.

The figure pulls a vintage brass compass from their pocket. The needle settles north.

FADE OUT."""

        return f"[Enhanced Screenplay Output]\n{prompt[:300]}...\n\n(Processed via CinemaEngine AI Model)"

    async def generate_structured(self, prompt: str, system_prompt: Optional[str] = None, schema_name: Optional[str] = None, schema: Optional[Any] = None) -> Dict[str, Any]:
        return {
            "project": {
                "title": "The Last Letter",
                "genre": "Drama / Psychological Thriller",
                "language": "en",
                "runtime_minutes": 15
            },
            "characters": [
                {
                    "name": "Ravi",
                    "role_type": "Lead",
                    "description": "A reclusive 42-year-old archivist haunted by past secrets. Analytical, paranoid, wearing worn linen clothing.",
                    "age": "42",
                    "wardrobe_notes": "Worn beige linen shirt, dark trousers, steel wire spectacles",
                    "scenes_present": ["SC-001", "SC-002", "SC-003", "SC-004"]
                },
                {
                    "name": "Ananya",
                    "role_type": "Supporting",
                    "description": "Ravi's estranged partner, seen in flashbacks and photographs. Poised, enigmatic, wearing a silk emerald scarf.",
                    "age": "38",
                    "wardrobe_notes": "Vintage emerald silk scarf, charcoal trench coat",
                    "scenes_present": ["SC-002", "SC-004"]
                },
                {
                    "name": "The Stranger / Watcher",
                    "role_type": "Supporting",
                    "description": "An ominous silhouette tracking Ravi's movements in the monsoon storm.",
                    "age": "Unknown",
                    "wardrobe_notes": "Heavy black drenched macintosh, fedora, leather gloves",
                    "scenes_present": ["SC-001", "SC-003"]
                }
            ],
            "locations": [
                {
                    "name": "Colonial Bungalow - Study",
                    "int_ext": "INT",
                    "description": "High ceilings, floor-to-ceiling bookshelves, antique mahogany desk, bay windows facing monsoon storm.",
                    "scene_count": 2,
                    "estimated_cost": 25000.0
                },
                {
                    "name": "Rain-Swept Veranda & Courtyard",
                    "int_ext": "EXT",
                    "description": "Overgrown garden walkway, stone pillars, heavy rain puddles reflecting street lamps.",
                    "scene_count": 2,
                    "estimated_cost": 18000.0
                }
            ],
            "scenes": [
                {
                    "scene_id": "SC-001",
                    "scene_number": 1,
                    "heading": "INT. OLD COLONIAL BUNGALOW - STUDY - NIGHT",
                    "int_ext": "INT",
                    "location": "Colonial Bungalow - Study",
                    "time": "Night",
                    "duration_estimate": "2 min 15 sec",
                    "characters": ["Ravi"],
                    "extras": [],
                    "props": ["Wax-sealed envelope", "Brass letter opener", "Antique desk lamp", "Vintage photograph"],
                    "wardrobe": ["Beige linen shirt", "Dark trousers", "Wireframe spectacles"],
                    "vehicles": [],
                    "lighting_needs": "Low-key chiaroscuro, 3200K warm tungsten practical lamp, blue rain rim kicker from window",
                    "sound_needs": "Monsoon rain on glass, rhythmic clock ticking, paper tear, distant thunder",
                    "vfx": "Subtle atmospheric dust motes in key light",
                    "sfx": "Foley: Envelope slit, paper unfolding, floorboard squeak",
                    "makeup": "Subtle sweat sheen on forehead, dark under-eye circles",
                    "difficulty": "Medium",
                    "special_equipment": "50mm T1.5 prime lens, Dana Dolly 4ft slider, 650W Arri tungsten fresnel",
                    "weather_requirement": "Heavy rain / lightning",
                    "continuity_requirements": "Envelope must remain sealed until halfway through shot 2; watch on left wrist shows 11:42 PM",
                    "action_description": "Ravi sits alone amidst towering bookshelves, slitting open the mysterious letter that arrived without postage.",
                    "dialogue_summary": "Ravi murmurs in disbelief as he recognizes Ananya's handwriting."
                },
                {
                    "scene_id": "SC-002",
                    "scene_number": 2,
                    "heading": "INT. OLD COLONIAL BUNGALOW - CORRIDOR - NIGHT",
                    "int_ext": "INT",
                    "location": "Colonial Bungalow - Study",
                    "time": "Night",
                    "duration_estimate": "1 min 45 sec",
                    "characters": ["Ravi"],
                    "extras": [],
                    "props": ["Flashlight", "Pocket knife"],
                    "wardrobe": ["Beige linen shirt", "Dark trousers"],
                    "vehicles": [],
                    "lighting_needs": "Dim ambient hallway light, high contrast flashlight beam creating moving hard shadows",
                    "sound_needs": "Wind howling through window cracks, muffled footsteps",
                    "vfx": "None",
                    "sfx": "Creaking wooden floorboards, wind whistling",
                    "makeup": "Heightened perspiration",
                    "difficulty": "Low",
                    "special_equipment": "35mm wide lens, handheld camera rig with Easyrig support",
                    "weather_requirement": "Windy interior draft",
                    "continuity_requirements": "Ravi holds flashlight in right hand, envelope folded in breast pocket",
                    "action_description": "Ravi investigates the creaking sound in the corridor, weaponizing the brass letter opener.",
                    "dialogue_summary": "Tense silence; Ravi calls out once, receiving no response."
                },
                {
                    "scene_id": "SC-003",
                    "scene_number": 3,
                    "heading": "EXT. RAIN-SWEPT VERANDA - NIGHT",
                    "int_ext": "EXT",
                    "location": "Rain-Swept Veranda & Courtyard",
                    "time": "Night",
                    "duration_estimate": "2 min 30 sec",
                    "characters": ["The Stranger / Watcher"],
                    "extras": [],
                    "props": ["Brass pocket compass", "Black umbrella", "Encrypted notebook"],
                    "wardrobe": ["Heavy black drenched trench coat", "Fedora", "Wet leather gloves"],
                    "vehicles": ["Parked black vintage sedan in driveway"],
                    "lighting_needs": "High contrast 5600K cool backlight, streetlamp silhouette, rain backlit with 2.5K HMI",
                    "sound_needs": "Heavy downpour, gutter splashing, engine idle in background",
                    "vfx": "Rain density enhancement if practical rain rig underperforms",
                    "sfx": "Metal compass snap, wet footfalls on gravel",
                    "makeup": "Rain-slicked jawline",
                    "difficulty": "High",
                    "special_equipment": "Rain machine / rain deflector on lens matte box, Ronin 2 gimbal, 85mm portrait telephoto",
                    "weather_requirement": "Continuous monsoon deluge",
                    "continuity_requirements": "Umbrella held in left hand, water dripping continuously off brim",
                    "action_description": "The shadowy figure watches Ravi through the lighted window and checks coordinates on the antique compass.",
                    "dialogue_summary": "Non-verbal scene. Cold physical presence."
                },
                {
                    "scene_id": "SC-004",
                    "scene_number": 4,
                    "heading": "EXT. VERANDA & DRIVEWAY - NIGHT - CONTINUOUS",
                    "int_ext": "EXT",
                    "location": "Rain-Swept Veranda & Courtyard",
                    "time": "Night",
                    "duration_estimate": "3 min 00 sec",
                    "characters": ["Ravi", "The Stranger / Watcher"],
                    "extras": [],
                    "props": ["Flashlight", "The Last Letter", "Brass compass"],
                    "wardrobe": ["Linen shirt (now damp)", "Black trench coat"],
                    "vehicles": ["Black vintage sedan"],
                    "lighting_needs": "Car headlight beams piercing fog, harsh rim lighting",
                    "sound_needs": "Car engine rev, screeching gravel, shout over storm",
                    "vfx": "Headlight volumetric beams in smoke machine haze",
                    "sfx": "Car door slam, rapid foot chase",
                    "makeup": "Rain-soaked hair for Ravi",
                    "difficulty": "High",
                    "special_equipment": "Steadicam / gimbal chase rig, car-mount lighting kit, fog machine",
                    "weather_requirement": "Storm with light ground fog",
                    "continuity_requirements": "Ravi's spectacles fogged up; letter clutched in left fist",
                    "action_description": "Ravi bursts outside into the rain. The Stranger retreats to the idling sedan, leaving a clue on the stone pillar.",
                    "dialogue_summary": "Ravi demands answers; the vehicle accelerates away into the dark."
                }
            ],
            "props": [
                "Wax-sealed envelope",
                "Brass letter opener",
                "Antique desk lamp",
                "Vintage photograph",
                "Flashlight",
                "Pocket knife",
                "Brass pocket compass",
                "Black umbrella",
                "Encrypted notebook"
            ],
            "wardrobe": [
                "Worn beige linen shirt",
                "Dark tailored trousers",
                "Wireframe spectacles",
                "Heavy black drenched trench coat",
                "Waterproof fedora",
                "Black leather gloves",
                "Vintage emerald silk scarf"
            ],
            "vehicles": [
                "1978 Black Ambassador or vintage sedan"
            ],
            "vfx_requirements": [
                "Atmospheric volumetric dust motes in study lamp beam",
                "Monsoon rain density enhancement in exterior night shots"
            ],
            "special_requirements": [
                "Rain machine and wet-down crew for exterior veranda",
                "Antique brass props sourced with period accuracy"
            ]
        }


class DemoEmbeddingProvider(EmbeddingProvider):
    async def generate_embedding(self, text: str) -> List[float]:
        # Return deterministic 128-dim normalized embedding based on hash
        import hashlib
        h = hashlib.sha256(text.encode()).digest()
        vec = [(b / 255.0) * 2.0 - 1.0 for b in h[:32]] * 4
        norm = sum(x*x for x in vec) ** 0.5 or 1.0
        return [round(x / norm, 4) for x in vec]


class DemoImageGenerationProvider(ImageGenerationProvider):
    async def generate_storyboard_image(self, prompt: str, scene_id: str, shot_number: int, aspect_ratio: str = "16:9") -> str:
        # Generate a premium cinematic storyboard frame as a clean data SVG image
        # This provides immediate, beautiful visual preview with camera angles, letterbox framing, and annotations
        safe_prompt = prompt[:120].replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="100%" height="100%">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b0f19" />
      <stop offset="50%" stop-color="#111827" />
      <stop offset="100%" stop-color="#030712" />
    </linearGradient>
    <linearGradient id="glow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.25" />
      <stop offset="100%" stop-color="#1d4ed8" stop-opacity="0.05" />
    </linearGradient>
    <radialGradient id="light" cx="60%" cy="40%" r="45%">
      <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.35" />
      <stop offset="50%" stop-color="#ea580c" stop-opacity="0.1" />
      <stop offset="100%" stop-color="#000000" stop-opacity="0" />
    </radialGradient>
  </defs>

  <!-- Background Canvas -->
  <rect width="1280" height="720" fill="url(#bg)" />
  
  <!-- Cinematic Vignette & Lighting -->
  <circle cx="750" cy="340" r="380" fill="url(#light)" />
  <rect x="60" y="60" width="1160" height="600" rx="8" fill="url(#glow)" stroke="#334155" stroke-width="1.5" stroke-dasharray="6 4" />

  <!-- Storyboard Composition Guide: Rule of Thirds -->
  <line x1="446" y1="60" x2="446" y2="660" stroke="#1e293b" stroke-width="1" />
  <line x1="833" y1="60" x2="833" y2="660" stroke="#1e293b" stroke-width="1" />
  <line x1="60" y1="260" x2="1220" y2="260" stroke="#1e293b" stroke-width="1" />
  <line x1="60" y1="460" x2="1220" y2="460" stroke="#1e293b" stroke-width="1" />

  <!-- Stylized Cinematic Silhouette Elements -->
  <!-- Desk & Lamp Silhouette -->
  <path d="M 320 520 L 960 520 L 990 620 L 290 620 Z" fill="#0f172a" opacity="0.9" />
  <!-- Character Silhouette -->
  <ellipse cx="640" cy="330" rx="42" ry="52" fill="#1e293b" />
  <path d="M 570 380 Q 640 370 710 380 L 750 520 L 530 520 Z" fill="#1e293b" />
  <!-- Desk Lamp Glow Cone -->
  <polygon points="800,280 840,310 940,510 740,510" fill="#f59e0b" opacity="0.2" />
  <circle cx="820" cy="295" r="16" fill="#fef08a" opacity="0.8" />

  <!-- Lens Aspect Ratio Matte (Cinemascope Letterbox 2.39:1 overlay) -->
  <rect x="0" y="0" width="1280" height="50" fill="#030712" />
  <rect x="0" y="670" width="1280" height="50" fill="#030712" />

  <!-- Frame Metadata Header -->
  <rect x="80" y="80" width="220" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1" />
  <text x="96" y="105" fill="#38bdf8" font-family="monospace" font-size="16" font-weight="bold">SCENE {scene_id} // SHOT #{shot_number}</text>

  <!-- Camera Reticle Crosshair -->
  <circle cx="640" cy="360" r="28" fill="none" stroke="#e2e8f0" stroke-width="1.5" stroke-opacity="0.4" />
  <line x1="640" y1="320" x2="640" y2="340" stroke="#e2e8f0" stroke-width="1.5" stroke-opacity="0.6" />
  <line x1="640" y1="380" x2="640" y2="400" stroke="#e2e8f0" stroke-width="1.5" stroke-opacity="0.6" />
  <line x1="600" y1="360" x2="620" y2="360" stroke="#e2e8f0" stroke-width="1.5" stroke-opacity="0.6" />
  <line x1="660" y1="360" x2="680" y2="360" stroke="#e2e8f0" stroke-width="1.5" stroke-opacity="0.6" />

  <!-- Bottom Visual Prompt Card -->
  <rect x="80" y="580" width="1120" height="65" rx="6" fill="#090d16" fill-opacity="0.85" stroke="#334155" stroke-width="1" />
  <text x="100" y="608" fill="#94a3b8" font-family="sans-serif" font-size="12" font-weight="bold" letter-spacing="1.5">AI STORYBOARD VISUAL DIRECTIVE:</text>
  <text x="100" y="632" fill="#f1f5f9" font-family="sans-serif" font-size="15">{safe_prompt}</text>

  <!-- Technical Spec Watermark -->
  <text x="1050" y="104" fill="#64748b" font-family="monospace" font-size="13">50mm T1.5 • 2.39:1 • 24 FPS</text>
</svg>"""
        encoded = base64.b64encode(svg.encode('utf-8')).decode('utf-8')
        return f"data:image/svg+xml;base64,{encoded}"


class DemoSpeechToTextProvider(SpeechToTextProvider):
    async def transcribe_audio(self, audio_bytes: bytes, filename: str) -> str:
        return """INT. OLD STUDY - NIGHT
Ravi discovers an old wax-sealed letter inside the vintage roll-top desk. As rain hammers against the glass outside, his hands tremble while opening it. He reads Ananya's confession and realizes someone is watching him from the veranda."""


class DemoTranslationProvider(TranslationProvider):
    async def translate_text(self, text: str, source_lang: str, target_lang: str, glossary: Optional[Dict[str, str]] = None) -> str:
        if target_lang == "hi":
            return """दृश्य १. रविचा जुना बंगला - अभ्यासिका - रात्र

खिडकीवर पावसाच्या जोरदार धारा कोसळत आहेत. विजांचा कडकडाट पुस्तकांच्या कपाटांवर लांब, थरथरणार्‍या सावल्या पाडत आहे.

रवि (४२ वर्षे, चुरगळलेला खादीचा कुर्ता, चेहऱ्यावर थकवा) एका जुन्या लाकडी मेजावर बसला आहे. एक पिवळसर टेबल लॅम्प अंधारात मंद प्रकाश पसरवत आहे.

थरथरत्या हातांनी तो एक सील केलेले पत्र उघडतो: शेवटचे पत्र.

रवि
(स्वतःशीच पुटपुटत)
अनन्या, तू तर म्हणाली होतीस की तू हे जाळून टाकलंस...

पत्रातून एक जुना फोटो निसटतो आणि टेबलावर पडतो.

रवि (पुढे)
दहा वर्षे उलटली... तरीही तू हा पत्ता जपून ठेवलास?

बाहेर कॉरिडॉरमध्ये लाकडी जमिनीवर पावलांचा संथ आवाज येतो. रवि स्तब्ध होतो. घड्याळाची टिकटिक वाढते.

दृश्य २. पावसाने भिजलेला व्हरांडा - रात्र - सलग

धुक्याने भरलेल्या काचेतून एक काळा कोट घातलेली सावली आतल्या खोलीकडे पाहत उभी आहे.

कट टू ब्लॅक."""
        elif target_lang == "mr":
            return """दृश्य १. जुना औपनिवेशिक बंगला - अध्ययन कक्ष - रात

खिड़कियों पर भारी बारिश की बूंदें टकरा रही हैं। बिजली की चमक किताबों की अलमारियों पर लम्बी परछाइयां डालती है।

रवि (४२ वर्ष, ढीला सूती कुर्ता, थकी हुई आँखें) एक पुराने महोगनी मेज पर बैठा है। पीतल का लैंप कमरे के अंधेरे में हल्की रोशनी बिखेर रहा है।

कांपते हाथों से वह मोम से सील किया हुआ लिफाफा खोलता है: अंतिम पत्र।

रवि
(धीमी आवाज में)
अनन्या, तुमने तो कसम खाई थी कि तुमने इसे जला दिया था।

कागज खुलते ही एक पुरानी तस्वीर मेज पर फिसल कर गिरती है।

रवि (आगे)
दस साल बीत गए... और तुमने अब भी ये सब संभाल कर रखा?

बाहर बरामदे में किसी के चलने की आहट होती है। रवि एकदम सन्न रह जाता है।

कट टू ब्लैक."""
        return text
