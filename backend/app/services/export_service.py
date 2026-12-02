import io
import json
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class ExportService:
    """Renders the Final Production Pack from persisted data only."""

    @staticmethod
    def generate_json(project_data: Dict[str, Any]) -> bytes:
        return json.dumps(project_data, indent=2, ensure_ascii=False).encode("utf-8")

    @staticmethod
    def generate_pdf(project_data: Dict[str, Any]) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=10,
        )
        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontSize=11,
            textColor=colors.HexColor("#475569"),
            spaceAfter=14,
        )
        h2_style = ParagraphStyle(
            "DocH2",
            parent=styles["Heading2"],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=12,
            spaceAfter=6,
        )
        script_style = ParagraphStyle(
            "DocScript",
            parent=styles["Normal"],
            fontName="Courier",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#0f172a"),
        )

        elements = []
        title = project_data.get("title", "Untitled Project")
        budget = project_data.get("budget", {})
        readiness = project_data.get("readiness", {})

        elements.append(Paragraph("FINAL PRODUCTION PACK", subtitle_style))
        elements.append(Paragraph(title.upper(), title_style))
        elements.append(
            Paragraph(
                f"Genre: {project_data.get('genre', 'Drama')} • "
                f"Type: {project_data.get('production_type', 'Short Film')} • "
                f"Status: {project_data.get('status', 'draft')}",
                subtitle_style,
            )
        )

        summary_data = [
            ["Metric", "Value", "Metric", "Value"],
            [
                "Scenes",
                str(len(project_data.get("scenes", []))),
                "Target Runtime",
                f"{project_data.get('target_duration', 0)} mins",
            ],
            [
                "Budget Total",
                f"{budget.get('currency_symbol', '₹')}{budget.get('total_budget', 0):,.2f}",
                "Production Readiness",
                f"{project_data.get('production_readiness', 0):.1f}%",
            ],
            [
                "Pack Ready",
                "YES" if readiness.get("ready") else "NO",
                "Generated",
                str(project_data.get("generated_at", ""))[:19],
            ],
        ]
        summary_table = Table(summary_data, colWidths=[120, 140, 120, 140])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 14))

        elements.append(Paragraph("1. READINESS CHECKLIST", h2_style))
        checklist_rows = [["Step", "Complete", "Detail"]]
        for step in readiness.get("steps", []):
            checklist_rows.append(
                [
                    step.get("label", ""),
                    "YES" if step.get("complete") else "NO",
                    step.get("detail", ""),
                ]
            )
        if len(checklist_rows) > 1:
            checklist = Table(checklist_rows, colWidths=[160, 60, 300])
            checklist.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(checklist)
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("2. SCREENPLAY", h2_style))
        screenplay = project_data.get("screenplay", "") or "No screenplay saved."
        for line in screenplay[:4000].split("\n"):
            if line.strip():
                elements.append(Paragraph(line.replace("&", "&amp;"), script_style))
            else:
                elements.append(Spacer(1, 3))
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("3. SCENE BREAKDOWN", h2_style))
        scene_rows = [["ID", "Heading", "Location", "Time", "Characters"]]
        for scene in project_data.get("scenes", []):
            scene_rows.append(
                [
                    scene.get("scene_id", "")[:10],
                    scene.get("heading", "")[:34],
                    scene.get("location", "")[:20],
                    scene.get("time", "")[:10],
                    ", ".join(scene.get("characters", []))[:28],
                ]
            )
        if len(scene_rows) > 1:
            scene_table = Table(scene_rows, colWidths=[50, 180, 115, 60, 115])
            scene_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(scene_table)
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("4. CONFIRMED BUDGET (INR)", h2_style))
        budget_rows = [["Category", "Line Item", "Qty", "Rate", "Total"]]
        for item in budget.get("items", []):
            budget_rows.append(
                [
                    item.get("category", "")[:14],
                    item.get("item_name", "")[:38],
                    str(item.get("quantity", 1)),
                    f"{item.get('unit_rate', 0):,.0f}",
                    f"{item.get('total_cost', 0):,.0f}",
                ]
            )
        if len(budget_rows) > 1:
            budget_table = Table(budget_rows, colWidths=[85, 215, 45, 75, 95])
            budget_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(budget_table)

        elements.append(Spacer(1, 10))
        elements.append(
            Paragraph(
                f"Subtotal: {budget.get('currency_symbol', '₹')}{budget.get('subtotal', 0):,.2f} • "
                f"Contingency ({budget.get('contingency_percentage', 0)}%): "
                f"{budget.get('currency_symbol', '₹')}{budget.get('contingency_amount', 0):,.2f} • "
                f"Total: {budget.get('currency_symbol', '₹')}{budget.get('total_budget', 0):,.2f}",
                subtitle_style,
            )
        )

        doc.build(elements)
        return buffer.getvalue()
