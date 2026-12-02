import json

from app.services.export_service import ExportService


def _pack_data():
    return {
        "title": "The Last Letter",
        "genre": "Drama",
        "production_type": "Short Film",
        "production_scale": "Indie",
        "target_duration": 15,
        "production_readiness": 100.0,
        "generated_at": "2026-01-01T00:00:00+00:00",
        "screenplay": "INT. STUDY - NIGHT\nRavi reads the letter.",
        "scenes": [
            {
                "scene_id": "SC-001",
                "scene_number": 1,
                "heading": "INT. STUDY - NIGHT",
                "location": "Old Study",
                "time": "Night",
                "duration_estimate": "2 min",
                "characters": ["Ravi"],
                "props": ["Old Letter"],
                "lighting_needs": "Low key",
            }
        ],
        "budget": {
            "currency": "INR",
            "currency_symbol": "₹",
            "subtotal": 315000.0,
            "contingency_percentage": 10.0,
            "contingency_amount": 31500.0,
            "total_budget": 346500.0,
            "items": [
                {
                    "category": "Actors",
                    "item_name": "Lead Actor",
                    "quantity": 4,
                    "unit": "days",
                    "unit_rate": 25000.0,
                    "total_cost": 100000.0,
                }
            ],
        },
        "readiness": {
            "ready": True,
            "steps": [
                {
                    "key": "screenplay",
                    "label": "Screenplay saved",
                    "complete": True,
                    "detail": "Stored.",
                }
            ],
            "missing": [],
        },
    }


def test_export_pdf_generation():
    pdf_bytes = ExportService.generate_pdf(_pack_data())
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF")


def test_export_json_uses_saved_data():
    raw = ExportService.generate_json(_pack_data())
    payload = json.loads(raw.decode("utf-8"))
    assert payload["title"] == "The Last Letter"
    assert payload["budget"]["total_budget"] == 346500.0
    assert payload["readiness"]["ready"] is True
