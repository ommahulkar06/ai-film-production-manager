import os
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.core.config import settings

# Ensure storage directory exists
os.makedirs(settings.STORAGE_PATH, exist_ok=True)

# Normalize database URL for SQLite if needed
db_url = settings.DATABASE_URL
if db_url.startswith("sqlite") and not db_url.startswith("sqlite+aiosqlite"):
    db_url = db_url.replace("sqlite://", "sqlite+aiosqlite://")

# Create engine
engine = create_async_engine(
    db_url,
    echo=False,
    future=True,
    connect_args={"check_same_thread": False} if "sqlite" in db_url else {}
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

Base = declarative_base()


if "sqlite" in db_url:
    @event.listens_for(engine.sync_engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    from app.models import (  # noqa: F401
        Project, Script, Scene, Character, Location, Shot,
        Budget, BudgetItem, Schedule, ScheduleDay, CastMember,
        CrewMember, EquipmentItem, StoryboardFrame, Translation,
        ContinuityIssue, OptimizationRecommendation, KnowledgeDocument,
        KnowledgeChunk, EvaluationRun, ReviewerFeedback, GenerationJob,
        AuditLog, Conversation, Message
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
