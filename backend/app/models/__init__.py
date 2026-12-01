import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from app.db.session import Base


def generate_uuid():
    return str(uuid.uuid4())


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    title = Column(String(255), nullable=False)
    genre = Column(String(100), default="Drama")
    primary_language = Column(String(50), default="en")
    additional_languages = Column(JSON, default=list)  # ["hi", "mr"]
    target_duration = Column(Integer, default=15)  # minutes
    estimated_runtime = Column(Integer, default=15)
    production_type = Column(String(100), default="Short Film")
    budget_range = Column(String(100), default="₹1,00,000 - ₹5,00,000")
    country_region = Column(String(100), default="India")
    production_scale = Column(String(100), default="Indie")
    target_audience = Column(String(200), default="General / Film Festivals")
    status = Column(String(50), default="draft")  # draft, processing, ready
    production_readiness = Column(Float, default=0.0)  # 0 to 100%
    ai_quality_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    scripts = relationship("Script", back_populates="project", cascade="all, delete-orphan")
    scenes = relationship("Scene", back_populates="project", cascade="all, delete-orphan")
    characters = relationship("Character", back_populates="project", cascade="all, delete-orphan")
    locations = relationship("Location", back_populates="project", cascade="all, delete-orphan")
    budgets = relationship("Budget", back_populates="project", cascade="all, delete-orphan")
    schedules = relationship("Schedule", back_populates="project", cascade="all, delete-orphan")
    storyboard_frames = relationship("StoryboardFrame", back_populates="project", cascade="all, delete-orphan")
    translations = relationship("Translation", back_populates="project", cascade="all, delete-orphan")
    continuity_issues = relationship("ContinuityIssue", back_populates="project", cascade="all, delete-orphan")
    recommendations = relationship("OptimizationRecommendation", back_populates="project", cascade="all, delete-orphan")
    evaluation_runs = relationship("EvaluationRun", back_populates="project", cascade="all, delete-orphan")
    reviewer_feedbacks = relationship("ReviewerFeedback", back_populates="project", cascade="all, delete-orphan")
    jobs = relationship("GenerationJob", back_populates="project", cascade="all, delete-orphan")
    cast_members = relationship("CastMember", back_populates="project", cascade="all, delete-orphan")
    crew_members = relationship("CrewMember", back_populates="project", cascade="all, delete-orphan")
    equipment_items = relationship("EquipmentItem", back_populates="project", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="project", cascade="all, delete-orphan")


class Script(Base):
    __tablename__ = "scripts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    raw_content = Column(Text, nullable=False)
    source_type = Column(String(50), default="text")  # text, upload_txt, upload_pdf, upload_docx, voice
    file_name = Column(String(255), nullable=True)
    detected_language = Column(String(50), default="en")
    enhanced_content = Column(Text, nullable=True)
    changes_made = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="scripts")


class Scene(Base):
    __tablename__ = "scenes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    scene_id = Column(String(50), nullable=False)  # SC-001
    scene_number = Column(Integer, nullable=False)
    heading = Column(String(255), nullable=False)  # INT. RAVI'S STUDY - NIGHT
    int_ext = Column(String(20), default="INT")
    location_name = Column(String(255), nullable=False)
    time_of_day = Column(String(50), default="NIGHT")
    duration_estimate = Column(String(50), default="1 min 30 sec")
    duration_seconds = Column(Integer, default=90)
    action_description = Column(Text, nullable=True)
    dialogue_summary = Column(Text, nullable=True)
    characters = Column(JSON, default=list)  # ["Ravi", "Meera"]
    extras = Column(JSON, default=list)
    props = Column(JSON, default=list)  # ["Old Letter", "Brass Lamp"]
    wardrobe = Column(JSON, default=list)  # ["Linen Shirt"]
    vehicles = Column(JSON, default=list)
    lighting_needs = Column(String(255), default="Low key, warm table lamp")
    sound_needs = Column(String(255), default="Ticking clock, rain ambiance")
    vfx = Column(String(255), default="None")
    sfx = Column(String(255), default="Letter burning sound effect")
    makeup = Column(String(255), default="Naturalistic, tired eyes")
    difficulty = Column(String(50), default="Medium")  # Low, Medium, High
    special_equipment = Column(String(255), default="50mm Prime, Dana Dolly")
    weather = Column(String(100), default="Rainy night")
    continuity_requirements = Column(Text, default="Letter must show burn marks from Scene 1")
    order_index = Column(Integer, default=1)

    project = relationship("Project", back_populates="scenes")
    shots = relationship("Shot", back_populates="scene", cascade="all, delete-orphan")


class Character(Base):
    __tablename__ = "characters"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    role_type = Column(String(50), default="Lead")  # Lead, Supporting, Cameo
    description = Column(Text, nullable=True)
    age = Column(String(50), nullable=True)
    wardrobe_notes = Column(Text, nullable=True)
    scenes_present = Column(JSON, default=list)

    project = relationship("Project", back_populates="characters")


class Location(Base):
    __tablename__ = "locations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    int_ext = Column(String(20), default="INT")
    description = Column(Text, nullable=True)
    scene_count = Column(Integer, default=1)
    total_duration_estimate = Column(String(50), default="5 mins")
    required_cast = Column(JSON, default=list)
    required_props = Column(JSON, default=list)
    equipment_needed = Column(JSON, default=list)
    estimated_cost = Column(Float, default=15000.0)
    travel_considerations = Column(Text, default="Central suburban access")

    project = relationship("Project", back_populates="locations")


class Shot(Base):
    __tablename__ = "shots"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    scene_id = Column(String(36), ForeignKey("scenes.id", ondelete="CASCADE"), nullable=False)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    shot_number = Column(Integer, nullable=False)
    shot_type = Column(String(50), default="Medium Close-Up")
    framing = Column(String(50), default="Medium")
    camera_angle = Column(String(50), default="Eye Level")
    camera_movement = Column(String(50), default="Slow Push-In")
    lens = Column(String(50), default="50mm T1.5")
    composition = Column(String(255), default="Rule of thirds, Ravi frame left")
    lighting = Column(String(255), default="Key light 45 deg, subtle warm kicker")
    depth_of_field = Column(String(50), default="Shallow (f/1.8)")
    subject = Column(String(100), default="Ravi opening letter")
    purpose = Column(String(255), default="Reveal emotional shock upon seeing the handwriting")
    reason = Column(Text, nullable=False)

    scene = relationship("Scene", back_populates="shots")


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    currency = Column(String(10), default="INR")
    currency_symbol = Column(String(10), default="₹")
    subtotal = Column(Float, default=0.0)
    contingency_percentage = Column(Float, default=10.0)
    contingency_amount = Column(Float, default=0.0)
    total_budget = Column(Float, default=0.0)
    low_budget = Column(Float, default=0.0)
    high_budget = Column(Float, default=0.0)
    assumptions = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="budgets")
    items = relationship("BudgetItem", back_populates="budget", cascade="all, delete-orphan")


class BudgetItem(Base):
    __tablename__ = "budget_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    budget_id = Column(String(36), ForeignKey("budgets.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(100), nullable=False)  # Actors, Camera, Crew, Location, etc.
    item_name = Column(String(255), nullable=False)
    quantity = Column(Float, default=1.0)
    unit = Column(String(50), default="days")
    unit_rate = Column(Float, default=0.0)
    total_cost = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)

    budget = relationship("Budget", back_populates="items")


class Schedule(Base):
    __tablename__ = "schedules"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    total_shooting_days = Column(Integer, default=4)
    optimization_notes = Column(Text, default="Grouped by location to minimize travel and equipment resets")
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="schedules")
    days = relationship("ScheduleDay", back_populates="schedule", cascade="all, delete-orphan")


class ScheduleDay(Base):
    __tablename__ = "schedule_days"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    schedule_id = Column(String(36), ForeignKey("schedules.id", ondelete="CASCADE"), nullable=False)
    day_number = Column(Integer, nullable=False)
    date_label = Column(String(50), default="Day 1")
    location_name = Column(String(255), nullable=False)
    scene_ids = Column(JSON, default=list)  # ["SC-001", "SC-003"]
    character_names = Column(JSON, default=list)
    equipment_summary = Column(Text, nullable=True)
    estimated_hours = Column(Float, default=9.5)
    notes = Column(Text, nullable=True)

    schedule = relationship("Schedule", back_populates="days")


class CastMember(Base):
    __tablename__ = "cast_members"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    character_name = Column(String(100), nullable=False)
    role_type = Column(String(50), default="Lead")
    actor_suggested = Column(String(100), default="TBD")
    shooting_days = Column(Integer, default=3)
    notes = Column(Text, nullable=True)

    project = relationship("Project", back_populates="cast_members")


class CrewMember(Base):
    __tablename__ = "crew_members"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    department = Column(String(100), nullable=False)  # Direction, Camera, Lighting, Sound, etc.
    role = Column(String(100), nullable=False)
    days_required = Column(Integer, default=4)
    notes = Column(Text, nullable=True)

    project = relationship("Project", back_populates="crew_members")


class EquipmentItem(Base):
    __tablename__ = "equipment_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(100), nullable=False)  # Camera, Lens, Lighting, Sound, Support
    item_name = Column(String(255), nullable=False)
    quantity = Column(Integer, default=1)
    daily_rate = Column(Float, default=3500.0)
    linked_shots = Column(JSON, default=list)
    notes = Column(Text, nullable=True)

    project = relationship("Project", back_populates="equipment_items")


class StoryboardFrame(Base):
    __tablename__ = "storyboard_frames"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    scene_id = Column(String(50), nullable=False)
    shot_id = Column(String(50), nullable=False)
    shot_number = Column(Integer, default=1)
    prompt = Column(Text, nullable=False)
    visual_description = Column(Text, nullable=False)
    camera = Column(String(100), default="50mm Prime Eye Level")
    angle = Column(String(50), default="Eye Level")
    lighting = Column(String(100), default="Moody chiaroscuro")
    style = Column(String(100), default="Cinematic film still, anamorphic 2.39:1")
    image_url = Column(Text, nullable=True)
    generation_status = Column(String(50), default="completed")  # queued, generating, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="storyboard_frames")


class Translation(Base):
    __tablename__ = "translations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    original_language = Column(String(20), default="en")
    target_language = Column(String(20), default="hi")
    translated_screenplay = Column(Text, nullable=False)
    quality_score = Column(Float, default=94.5)
    terminology_warnings = Column(JSON, default=list)
    consistency_warnings = Column(JSON, default=list)
    issues = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="translations")


class ContinuityIssue(Base):
    __tablename__ = "continuity_issues"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    scene_from_id = Column(String(50), nullable=False)
    scene_to_id = Column(String(50), nullable=False)
    category = Column(String(50), default="Wardrobe")  # Wardrobe, Props, Time, Character, Weather
    severity = Column(String(20), default="warning")  # info, warning, high
    issue_text = Column(Text, nullable=False)
    suggestion = Column(Text, nullable=True)
    resolved = Column(Boolean, default=False)

    project = relationship("Project", back_populates="continuity_issues")


class OptimizationRecommendation(Base):
    __tablename__ = "optimization_recommendations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(50), default="Location")  # Location, Time, Cost, Equipment, Crew
    current_plan = Column(Text, nullable=False)
    suggested_plan = Column(Text, nullable=False)
    potential_savings = Column(String(100), default="₹45,000 / 1 Shooting Day")
    reason = Column(Text, nullable=False)

    project = relationship("Project", back_populates="recommendations")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    title = Column(String(255), nullable=False)
    category = Column(String(100), default="Cinematography")
    content = Column(Text, nullable=False)
    metadata_info = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    chunks = relationship("KnowledgeChunk", back_populates="document", cascade="all, delete-orphan")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, default=0)
    text = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=True)  # List of floats or vector
    tags = Column(JSON, default=list)

    document = relationship("KnowledgeDocument", back_populates="chunks")


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    run_name = Column(String(100), default="Benchmark Validation Run")
    dataset_name = Column(String(100), default="CinemaBench-v1 (Held-out Test Suite)")
    overall_score = Column(Float, default=92.4)
    script_score = Column(Float, default=94.0)
    scene_score = Column(Float, default=91.5)
    character_score = Column(Float, default=95.0)
    translation_score = Column(Float, default=93.2)
    camera_score = Column(Float, default=90.8)
    budget_score = Column(Float, default=92.0)
    storyboard_score = Column(Float, default=89.5)
    target_achieved = Column(Boolean, default=True)  # >= 90%
    metrics_detail = Column(JSON, default=dict)
    module_weaknesses = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="evaluation_runs")


class ReviewerFeedback(Base):
    __tablename__ = "reviewer_feedback"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    reviewer_name = Column(String(100), default="Lead Producer")
    accuracy_score = Column(Integer, default=5)  # 1 to 5
    relevance_score = Column(Integer, default=5)
    consistency_score = Column(Integer, default=5)
    quality_score = Column(Integer, default=5)
    translation_score = Column(Integer, default=5)
    camera_score = Column(Integer, default=5)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="reviewer_feedbacks")


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    job_type = Column(String(100), default="full_production_pipeline")
    status = Column(String(50), default="queued")  # queued, processing, completed, failed
    current_step = Column(Integer, default=0)
    total_steps = Column(Integer, default=10)
    progress_percentage = Column(Integer, default=0)
    message = Column(String(255), default="Initializing job")
    error_message = Column(Text, nullable=True)
    result_payload = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="jobs")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), nullable=True)
    action = Column(String(100), nullable=False)
    model_used = Column(String(100), nullable=True)
    execution_time_ms = Column(Integer, default=0)
    tokens_used = Column(Integer, default=0)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(255), default="New conversation")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="conversations")
    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False, default="")
    model_used = Column(String(150), nullable=True)
    provider = Column(String(50), nullable=True)
    used_fallback = Column(Boolean, default=False)
    usage = Column(JSON, default=dict)
    metadata_info = Column(JSON, default=dict)
    status = Column(String(20), default="completed")  # streaming, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")
