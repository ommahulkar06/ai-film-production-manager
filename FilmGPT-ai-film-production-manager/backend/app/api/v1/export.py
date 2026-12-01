from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db
from app.models import Project, Script, Scene, Budget, BudgetItem, Schedule
from app.services.export_service import ExportService

router = APIRouter()


async def assemble_export_data(project_id: str, db: AsyncSession):
    proj_stmt = select(Project).where(Project.id == project_id)
    project = (await db.execute(proj_stmt)).scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    s_res = (await db.execute(select(Script).where(Script.project_id == project_id).order_by(desc(Script.created_at)))).scalars().first()
    scenes = (await db.execute(select(Scene).where(Scene.project_id == project_id).order_by(Scene.scene_number))).scalars().all()
    b_res = (await db.execute(select(Budget).where(Budget.project_id == project_id).order_by(desc(Budget.created_at)))).scalars().first()
    b_items = (await db.execute(select(BudgetItem).where(BudgetItem.budget_id == b_res.id))).scalars().all() if b_res else []
    sched_res = (await db.execute(select(Schedule).where(Schedule.project_id == project_id).order_by(desc(Schedule.created_at)))).scalars().first()

    scenes_data = [
        {
            "scene_id": s.scene_id,
            "scene_number": s.scene_number,
            "heading": s.heading,
            "location": s.location_name,
            "time": s.time_of_day,
            "duration_estimate": s.duration_estimate,
            "characters": s.characters or [],
            "props": s.props or [],
            "lighting_needs": s.lighting_needs
        }
        for s in scenes
    ]

    budget_data = {
        "total_budget": b_res.total_budget if b_res else 0,
        "subtotal": b_res.subtotal if b_res else 0,
        "contingency_amount": b_res.contingency_amount if b_res else 0,
        "items": [
            {
                "category": i.category,
                "item_name": i.item_name,
                "quantity": i.quantity,
                "unit_rate": i.unit_rate,
                "total_cost": i.total_cost
            }
            for i in b_items
        ]
    }

    return {
        "title": project.title,
        "genre": project.genre,
        "production_scale": project.production_scale,
        "target_duration": project.target_duration,
        "shooting_days": sched_res.total_shooting_days if sched_res else 4,
        "production_readiness": project.production_readiness,
        "ai_quality_score": project.ai_quality_score,
        "enhanced_screenplay": s_res.enhanced_content if s_res else (s_res.raw_content if s_res else ""),
        "scenes": scenes_data,
        "budget": budget_data
    }


@router.get("/{project_id}/export/pdf")
async def export_pdf(project_id: str, db: AsyncSession = Depends(get_db)):
    data = await assemble_export_data(project_id, db)
    pdf_bytes = ExportService.generate_pdf(data)
    filename = f"{data['title'].replace(' ', '_')}_Production_Package.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/{project_id}/export/docx")
async def export_docx(project_id: str, db: AsyncSession = Depends(get_db)):
    data = await assemble_export_data(project_id, db)
    docx_bytes = ExportService.generate_docx(data)
    filename = f"{data['title'].replace(' ', '_')}_Production_Package.docx"

    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/{project_id}/export/zip")
async def export_zip(project_id: str, db: AsyncSession = Depends(get_db)):
    data = await assemble_export_data(project_id, db)
    zip_bytes = ExportService.generate_zip(data)
    filename = f"{data['title'].replace(' ', '_')}_Production_Package.zip"

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
