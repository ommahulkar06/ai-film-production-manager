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


class ScriptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    raw_content: str
    source_type: str
    file_name: Optional[str] = None
    detected_language: str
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


# --- SCENE SCHEMAS (Screen Breakdown) ---
class SceneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    scene_id: str
    scene_number: int
    heading: str
    int_ext: str
    location_name: str
    time_of_day: str
    duration_estimate: str
    action_description: Optional[str] = None
    dialogue_summary: Optional[str] = None
    characters: List[str] = Field(default_factory=list)
    extras: List[str] = Field(default_factory=list)
    props: List[str] = Field(default_factory=list)
    wardrobe: List[str] = Field(default_factory=list)
    vehicles: List[str] = Field(default_factory=list)
    lighting_needs: str = ""
    sound_needs: str = ""
    vfx: str = "None"
    sfx: str = "None"
    makeup: str = "Natural"
    difficulty: str = "Medium"
    special_equipment: str = ""
    weather: str = ""
    continuity_requirements: str = ""
    order_index: int = 1


class SceneUpdate(BaseModel):
    heading: Optional[str] = None
    int_ext: Optional[str] = None
    location_name: Optional[str] = None
    time_of_day: Optional[str] = None
    duration_estimate: Optional[str] = None
    action_description: Optional[str] = None
    dialogue_summary: Optional[str] = None
    characters: Optional[List[str]] = None
    extras: Optional[List[str]] = None
    props: Optional[List[str]] = None
    wardrobe: Optional[List[str]] = None
    vehicles: Optional[List[str]] = None
    lighting_needs: Optional[str] = None
    sound_needs: Optional[str] = None
    vfx: Optional[str] = None
    sfx: Optional[str] = None
    makeup: Optional[str] = None
    difficulty: Optional[str] = None
    special_equipment: Optional[str] = None
    weather: Optional[str] = None
    continuity_requirements: Optional[str] = None


class BreakdownResponse(BaseModel):
    project_id: str
    scene_count: int
    character_count: int
    location_count: int
    model_used: str
    provider: str
    demo_mode: bool
    used_fallback: bool = False
    scenes: List[SceneResponse] = Field(default_factory=list)


# --- BUDGET INPUT SCHEMAS ---
class BudgetCalculateRequest(BaseModel):
    shooting_days: Optional[int] = Field(None, ge=1, le=365)
    lead_actors_count: Optional[int] = Field(None, ge=1, le=50)
    supporting_actors_count: Optional[int] = Field(None, ge=0, le=200)
    locations_count: Optional[int] = Field(None, ge=1, le=100)
    crew_headcount: Optional[int] = Field(None, ge=1, le=500)
    contingency_percentage: float = Field(10.0, ge=0, le=100)


class BudgetItemCreate(BaseModel):
    category: str = Field(..., min_length=1, max_length=100)
    item_name: str = Field(..., min_length=1, max_length=255)
    quantity: float = Field(1.0, ge=0)
    unit: str = Field("fixed", min_length=1, max_length=50)
    unit_rate: float = Field(..., ge=0)
    notes: Optional[str] = None


class BudgetSuggestion(BaseModel):
    title: str
    detail: str
    estimated_savings: Optional[str] = None


class BudgetSuggestionList(BaseModel):
    suggestions: List[BudgetSuggestion] = Field(default_factory=list)


class BudgetSuggestionsResponse(BaseModel):
    suggestions: List[BudgetSuggestion] = Field(default_factory=list)
    model_used: str
    provider: str
    demo_mode: bool


# --- DASHBOARD SUMMARY SCHEMAS ---
class DashboardSummaryResponse(BaseModel):
    project_id: str
    title: str
    genre: str
    status: str
    scene_count: int
    character_count: int
    location_count: int
    estimated_budget: float
    currency_symbol: str
    production_readiness: float
    script_present: bool
    scenes_present: bool
    budget_present: bool
    updated_at: datetime


class RecentProjectSummary(BaseModel):
    id: str
    title: str
    genre: str
    status: str
    production_readiness: float
    scene_count: int
    budget_total: float
    currency_symbol: str
    updated_at: datetime


class RecentActivity(BaseModel):
    job_id: str
    project_id: str
    project_title: str
    job_type: str
    status: str
    message: str
    updated_at: datetime


class GlobalDashboardResponse(BaseModel):
    total_projects: int
    total_scenes: int
    total_budget: float
    currency_symbol: str
    ready_projects: int
    draft_projects: int
    recent_projects: List[RecentProjectSummary] = Field(default_factory=list)
    recent_activities: List[RecentActivity] = Field(default_factory=list)
    model_used: str
    demo_mode: bool


# --- FINAL PRODUCTION PACK SCHEMAS ---
class PackStepStatus(BaseModel):
    key: str
    label: str
    complete: bool
    detail: str
    action_tab: Optional[str] = None


class PackReadinessResponse(BaseModel):
    project_id: str
    ready: bool
    steps: List[PackStepStatus] = Field(default_factory=list)
    missing: List[str] = Field(default_factory=list)
    model_used: str
    demo_mode: bool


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
