from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# --- PROJECT SCHEMAS ---
class ProjectCreate(BaseModel):
    title: str = Field(..., json_schema_extra={"example": "The Last Letter"})
    genre: str = Field("Drama / Thriller", json_schema_extra={"example": "Drama / Thriller"})
    primary_language: str = Field("en", json_schema_extra={"example": "en"})
    additional_languages: List[str] = Field(default_factory=lambda: ["hi", "mr"])
    target_duration: int = Field(15, ge=1, le=240)
    estimated_runtime: int = Field(15, ge=1, le=240)
    production_type: str = Field("Short Film")
    budget_range: str = Field("₹1,00,000 - ₹5,00,000")
    country_region: str = Field("India")
    production_scale: str = Field("Indie")
    target_audience: str = Field("General / Film Festivals")


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    genre: Optional[str] = None
    primary_language: Optional[str] = None
    additional_languages: Optional[List[str]] = None
    target_duration: Optional[int] = None
    production_type: Optional[str] = None
    budget_range: Optional[str] = None
    status: Optional[str] = None


class ProjectResponse(ProjectCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    production_readiness: float
    ai_quality_score: float
    created_at: datetime
    updated_at: datetime


# --- SCRIPT SCHEMAS ---
class ScriptInput(BaseModel):
    content: str
    source_type: str = "text"  # text, upload_txt, upload_pdf, upload_docx, voice
    file_name: Optional[str] = None


class ScriptEnhanceRequest(BaseModel):
    instructions: Optional[str] = "Enhance screenplay to standard industry master-scene format with vivid sensory actions and sharp subtext."


class ScriptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    raw_content: str
    source_type: str
    file_name: Optional[str] = None
    detected_language: str
    enhanced_content: Optional[str] = None
    changes_made: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime


# --- STRUCTURED LLM ANALYZER SCHEMAS ---
class AnalyzedProjectMeta(BaseModel):
    title: str
    genre: str
    language: str
    runtime_minutes: int


class AnalyzedCharacter(BaseModel):
    name: str
    role_type: str = "Lead"  # Lead, Supporting, Background
    description: str
    age: Optional[str] = None
    wardrobe_notes: Optional[str] = None
    scenes_present: List[str] = Field(default_factory=list)


class AnalyzedLocation(BaseModel):
    name: str
    int_ext: str = "INT"
    description: str
    scene_count: int = 1
    estimated_cost: float = 15000.0


class AnalyzedScene(BaseModel):
    scene_id: str  # SC-001
    scene_number: int
    heading: str  # INT. RAVI'S STUDY - NIGHT
    int_ext: str = "INT"
    location: str
    time: str = "Night"
    duration_estimate: str = "1 min 30 sec"
    characters: List[str] = Field(default_factory=list)
    extras: List[str] = Field(default_factory=list)
    props: List[str] = Field(default_factory=list)
    wardrobe: List[str] = Field(default_factory=list)
    vehicles: List[str] = Field(default_factory=list)
    lighting_needs: str = "Low key, warm tungsten"
    sound_needs: str = "Rain ambience, ticking clock"
    vfx: str = "None"
    sfx: str = "Paper rustle"
    makeup: str = "Naturalistic"
    difficulty: str = "Medium"
    special_equipment: str = "50mm Prime, Dana Dolly"
    weather_requirement: str = "Rainy"
    continuity_requirements: str = "Letter remains unopened until Scene 2"
    action_description: Optional[str] = None
    dialogue_summary: Optional[str] = None


class StructuredScriptAnalysis(BaseModel):
    project: AnalyzedProjectMeta
    characters: List[AnalyzedCharacter] = Field(default_factory=list)
    locations: List[AnalyzedLocation] = Field(default_factory=list)
    scenes: List[AnalyzedScene] = Field(default_factory=list)
    props: List[str] = Field(default_factory=list)
    wardrobe: List[str] = Field(default_factory=list)
    vehicles: List[str] = Field(default_factory=list)
    vfx_requirements: List[str] = Field(default_factory=list)
    special_requirements: List[str] = Field(default_factory=list)


# --- SHOT & CAMERA SCHEMAS ---
class ShotSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    shot_number: int
    shot_type: str
    framing: str
    camera_angle: str
    camera_movement: str
    lens: str
    composition: str
    lighting: str
    depth_of_field: str
    subject: str
    purpose: str
    reason: str


class SceneWithShotsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scene_id: str
    scene_number: int
    heading: str
    location: str
    time: str
    shots: List[ShotSchema]


class ShotListResponse(BaseModel):
    shots: List[ShotSchema] = Field(default_factory=list)


# --- BUDGET SCHEMAS ---
class BudgetItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    category: str
    item_name: str
    quantity: float
    unit: str
    unit_rate: float
    total_cost: float
    notes: Optional[str] = None


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    currency: str
    currency_symbol: str
    subtotal: float
    contingency_percentage: float
    contingency_amount: float
    total_budget: float
    low_budget: float
    high_budget: float
    assumptions: List[str] = Field(default_factory=list)
    items: List[BudgetItemSchema] = Field(default_factory=list)


# --- PRODUCTION & SCHEDULE SCHEMAS ---
class ScheduleDaySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day_number: int
    date_label: str
    location_name: str
    scene_ids: List[str]
    character_names: List[str]
    equipment_summary: str
    estimated_hours: float
    notes: Optional[str] = None


class ScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    total_shooting_days: int
    optimization_notes: str
    days: List[ScheduleDaySchema] = Field(default_factory=list)


class CastMemberSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    character_name: str
    role_type: str
    actor_suggested: str
    shooting_days: int
    notes: Optional[str] = None


class CrewMemberSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    department: str
    role: str
    days_required: int
    notes: Optional[str] = None


class EquipmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category: str
    item_name: str
    quantity: int
    daily_rate: float
    linked_shots: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


# --- STORYBOARD SCHEMAS ---
class StoryboardFrameSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scene_id: str
    shot_id: str
    shot_number: int
    prompt: str
    visual_description: str
    camera: str
    angle: str
    lighting: str
    style: str
    image_url: Optional[str] = None
    generation_status: str


# --- MULTILINGUAL & TRANSLATION SCHEMAS ---
class TranslationRequest(BaseModel):
    target_language: str = Field(..., json_schema_extra={"example": "hi"})


class TranslationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    original_language: str
    target_language: str
    translated_screenplay: str
    quality_score: float
    terminology_warnings: List[str] = Field(default_factory=list)
    consistency_warnings: List[str] = Field(default_factory=list)
    issues: List[str] = Field(default_factory=list)


# --- CONTINUITY & OPTIMIZATION SCHEMAS ---
class ContinuityIssueSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scene_from_id: str
    scene_to_id: str
    category: str
    severity: str
    issue_text: str
    suggestion: Optional[str] = None
    resolved: bool = False


class OptimizationRecommendationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    current_plan: str
    suggested_plan: str
    potential_savings: str
    reason: str


# --- EVALUATION & HUMAN REVIEW SCHEMAS ---
class EvaluationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    run_name: str
    dataset_name: str
    overall_score: float
    script_score: float
    scene_score: float
    character_score: float
    translation_score: float
    camera_score: float
    budget_score: float
    storyboard_score: float
    target_achieved: bool
    metrics_detail: Dict[str, Any] = Field(default_factory=dict)
    module_weaknesses: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime


class ReviewerFeedbackCreate(BaseModel):
    reviewer_name: str = "Lead Reviewer"
    accuracy_score: int = Field(5, ge=1, le=5)
    relevance_score: int = Field(5, ge=1, le=5)
    consistency_score: int = Field(5, ge=1, le=5)
    quality_score: int = Field(5, ge=1, le=5)
    translation_score: int = Field(5, ge=1, le=5)
    camera_score: int = Field(5, ge=1, le=5)
    notes: Optional[str] = None


class ReviewerFeedbackResponse(ReviewerFeedbackCreate):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    created_at: datetime


# --- GENERATION JOB SCHEMAS ---
class JobStatusResponse(BaseModel):
    job_id: str
    project_id: str
    job_type: str
    status: str  # queued, processing, completed, failed
    current_step: int
    total_steps: int
    progress_percentage: int
    message: str
    error_message: Optional[str] = None
    result_payload: Optional[Dict[str, Any]] = None


# --- RAG SCHEMAS ---
class KnowledgeDocCreate(BaseModel):
    title: str
    category: str
    content: str
    metadata_info: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeSearchResult(BaseModel):
    chunk_id: str
    title: str
    category: str
    text: str
    score: float


# --- DASHBOARD SUMMARY SCHEMA ---
class DashboardSummaryResponse(BaseModel):
    project_id: str
    title: str
    genre: str
    scene_count: int
    character_count: int
    location_count: int
    shooting_days: int
    estimated_budget: float
    currency_symbol: str
    production_readiness: float
    ai_quality_score: float
    continuity_warning_count: int
    recent_generations: List[Dict[str, Any]]
    model_used: str
    is_demo_mode: bool


# --- FILMGPT ASSISTANT SCHEMAS ---
class ConversationCreate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    project_id: Optional[str] = None


class ConversationUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: str
    content: str
    model_used: Optional[str] = None
    provider: Optional[str] = None
    used_fallback: bool = False
    usage: Dict[str, Any] = Field(default_factory=dict)
    metadata_info: Dict[str, Any] = Field(default_factory=dict)
    status: str
    created_at: datetime


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str] = None
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str] = None
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=20000)
    project_id: Optional[str] = None


class MessageSendResponse(BaseModel):
    conversation: ConversationSummary
    user_message: MessageResponse
    assistant_message: MessageResponse


class MessageRegenerateRequest(BaseModel):
    project_id: Optional[str] = None


class ProductionActionRequest(BaseModel):
    project_id: str
    confirm: bool = False


class ProductionActionResponse(BaseModel):
    requires_confirmation: bool
    message: str
    job: Optional[JobStatusResponse] = None
