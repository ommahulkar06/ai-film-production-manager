import pytest
from app.services.export_service import ExportService
from app.services.storyboard_generator import StoryboardGenerator
from app.schemas import ShotSchema


def test_export_pdf_and_docx_generation():
    mock_project_data = {
        "title": "The Last Letter",
        "genre": "Drama",
        "production_scale": "Indie",
        "target_duration": 15,
        "shooting_days": 4,
        "production_readiness": 90.0,
        "ai_quality_score": 92.5,
        "enhanced_screenplay": "INT. STUDY - NIGHT\nRavi reads the letter.",
        "scenes": [
            {
                "scene_id": "SC-001",
                "heading": "INT. STUDY - NIGHT",
                "location": "Old Study",
                "time": "Night",
                "duration_estimate": "2 min",
                "characters": ["Ravi"],
                "props": ["Old Letter"],
                "lighting_needs": "Low key"
            }
        ],
        "budget": {
            "total_budget": 350000.0,
            "subtotal": 315000.0,
            "contingency_amount": 35000.0,
            "items": [
                {
                    "category": "Actors",
                    "item_name": "Lead Actor",
                    "quantity": 4,
                    "unit_rate": 25000.0,
                    "total_cost": 100000.0
                }
            ]
        }
    }

    pdf_bytes = ExportService.generate_pdf(mock_project_data)
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF")

    docx_bytes = ExportService.generate_docx(mock_project_data)
    assert len(docx_bytes) > 500

    zip_bytes = ExportService.generate_zip(mock_project_data)
    assert len(zip_bytes) > 1000


def test_storyboard_frame_generation():
    import asyncio
    gen = StoryboardGenerator()
    shot = ShotSchema(
        id="shot-1",
        shot_number=1,
        shot_type="Extreme Wide",
        framing="Wide",
        camera_angle="Eye Level",
        camera_movement="Slow Dolly In",
        lens="24mm",
        composition="Rule of thirds",
        lighting="Chiaroscuro",
        depth_of_field="Deep",
        subject="Ravi at desk",
        purpose="Establish isolation",
        reason="Visual impact"
    )

    frame = asyncio.run(gen.generate_frame("SC-001", shot))
    assert frame["scene_id"] == "SC-001"
    assert frame["shot_number"] == 1
    assert "data:image/svg+xml;base64" in frame["image_url"]
    assert frame["generation_status"] == "completed"
