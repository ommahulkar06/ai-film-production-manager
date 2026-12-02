import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project, Script

logger = logging.getLogger(__name__)

DEMO_SCRIPT_CONTENT = """SCENE 1: INT. OLD STUDY - NIGHT
Rain lashes against the window. Ravi (42), an archivist with tired eyes and a beige linen shirt, sits at his cluttered wooden desk. A single brass lamp lights the papers.
He picks up a wax-sealed envelope labeled 'THE LAST LETTER' that arrived without postage.
His hands shake as he uses a brass letter opener to break the seal.
Inside is a handwritten note from Ananya: 'You swore you burned it, Ravi. But secrets have a way of surfacing.'
A black-and-white photograph falls out onto the desk.
Suddenly, a floorboard creaks in the dark hallway outside. Ravi freezes. He looks at his wristwatch: 11:42 PM.

SCENE 2: INT. CORRIDOR - NIGHT
Ravi grabs a flashlight and steps cautiously into the corridor. The wind howls through cracks in the shutters.
He whispers: 'Who is there?'
No answer. A shadow moves at the far end near the back veranda door.

SCENE 3: EXT. RAIN-SWEPT VERANDA - NIGHT
Outside in the pouring monsoon rain, a silhouetted figure in a heavy drenched trench coat and fedora stands motionless.
The figure glances up at the study window, checks an antique brass pocket compass, and pockets a notebook.

SCENE 4: EXT. DRIVEWAY - NIGHT - CONTINUOUS
Ravi pushes open the veranda door into the storm.
The stranger retreats into a vintage black sedan idling in the driveway. Headlights illuminate Ravi's drenched face.
The car speeds away into the darkness, leaving tire tracks in the mud."""


async def seed_demo_project_if_needed(db: AsyncSession):
    """Seed only the project and screenplay.

    Generated scenes and budgets are never fabricated on startup. The user must
    run Screen Breakdown and Budget Estimator explicitly.
    """
    stmt = select(Project).where(Project.title == "The Last Letter")
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        logger.info("Demo project 'The Last Letter' already exists.")
        return existing.id

    logger.info("Seeding demo project 'The Last Letter' (project + screenplay only).")
    project = Project(
        title="The Last Letter",
        genre="Drama / Psychological Thriller",
        primary_language="en",
        additional_languages=["hi", "mr"],
        target_duration=15,
        estimated_runtime=15,
        production_type="Short Film",
        budget_range="₹2,50,000 - ₹4,50,000",
        country_region="India (Maharashtra / Konkan Coast)",
        production_scale="Independent Cinema",
        target_audience="Film Festival Circuit & Digital Premiere",
        status="draft",
        production_readiness=0.0,
        ai_quality_score=0.0,
    )
    db.add(project)
    await db.flush()

    db.add(
        Script(
            project_id=project.id,
            raw_content=DEMO_SCRIPT_CONTENT,
            source_type="text",
            file_name="the_last_letter_rough_draft.txt",
            detected_language="en",
        )
    )
    await db.commit()
    return project.id
