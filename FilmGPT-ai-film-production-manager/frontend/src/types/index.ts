export interface Project {
  id: string;
  title: string;
  genre: string;
  primary_language: string;
  additional_languages: string[];
  target_duration: number;
  estimated_runtime: number;
  production_type: string;
  budget_range: string;
  country_region: string;
  production_scale: string;
  target_audience: string;
  status: string;
  production_readiness: number;
  ai_quality_score: number;
  created_at: string;
  updated_at: string;
}

export interface Script {
  id: string;
  project_id: string;
  raw_content: string;
  source_type: string;
  file_name?: string;
  detected_language: string;
  enhanced_content?: string;
  changes_made: Array<{ change: string; category: string }>;
  created_at: string;
}

export interface Scene {
  id: string;
  project_id: string;
  scene_id: string;
  scene_number: number;
  heading: string;
  int_ext: string;
  location_name: string;
  time_of_day: string;
  duration_estimate: string;
  action_description?: string;
  dialogue_summary?: string;
  characters: string[];
  extras: string[];
  props: string[];
  wardrobe: string[];
  vehicles: string[];
  lighting_needs: string;
  sound_needs: string;
  vfx: string;
  sfx: string;
  makeup: string;
  difficulty: string;
  special_equipment: string;
  weather: string;
  continuity_requirements: string;
  order_index: number;
}

export interface Shot {
  id: string;
  scene_id: string;
  project_id: string;
  shot_number: number;
  shot_type: string;
  framing: string;
  camera_angle: string;
  camera_movement: string;
  lens: string;
  composition: string;
  lighting: string;
  depth_of_field: string;
  subject: string;
  purpose: string;
  reason: string;
}

export interface BudgetItem {
  id?: string;
  category: string;
  item_name: string;
  quantity: number;
  unit: string;
  unit_rate: number;
  total_cost: number;
  notes?: string;
}

export interface Budget {
  id: string;
  project_id: string;
  currency: string;
  currency_symbol: string;
  subtotal: number;
  contingency_percentage: number;
  contingency_amount: number;
  total_budget: number;
  low_budget: number;
  high_budget: number;
  assumptions: string[];
  items: BudgetItem[];
}

export interface ScheduleDay {
  day_number: number;
  date_label: string;
  location_name: string;
  scene_ids: string[];
  character_names: string[];
  equipment_summary: string;
  estimated_hours: number;
  notes?: string;
}

export interface Schedule {
  id: string;
  project_id: string;
  total_shooting_days: number;
  optimization_notes: string;
  days: ScheduleDay[];
}

export interface CastMember {
  id?: string;
  character_name: string;
  role_type: string;
  actor_suggested: string;
  shooting_days: number;
  notes?: string;
}

export interface CrewMember {
  id?: string;
  department: string;
  role: string;
  days_required: number;
  notes?: string;
}

export interface EquipmentItem {
  id?: string;
  category: string;
  item_name: string;
  quantity: number;
  daily_rate: number;
  notes?: string;
}

export interface StoryboardFrame {
  id: string;
  scene_id: string;
  shot_id: string;
  shot_number: number;
  prompt: string;
  visual_description: string;
  camera: string;
  angle: string;
  lighting: string;
  style: string;
  image_url?: string;
  generation_status: string;
}

export interface Translation {
  id: string;
  project_id: string;
  original_language: string;
  target_language: string;
  translated_screenplay: string;
  quality_score: number;
  terminology_warnings: string[];
  consistency_warnings: string[];
  issues: string[];
  created_at: string;
}

export interface ContinuityIssue {
  id: string;
  scene_from_id: string;
  scene_to_id: string;
  category: string;
  severity: "info" | "warning" | "high";
  issue_text: string;
  suggestion?: string;
  resolved: boolean;
}

export interface OptimizationRecommendation {
  id: string;
  category: string;
  current_plan: string;
  suggested_plan: string;
  potential_savings: string;
  reason: string;
}

export interface EvaluationRun {
  id: string;
  project_id: string;
  run_name: string;
  dataset_name: string;
  overall_score: number;
  script_score: number;
  scene_score: number;
  character_score: number;
  translation_score: number;
  camera_score: number;
  budget_score: number;
  storyboard_score: number;
  target_achieved: boolean;
  metrics_detail: Record<string, any>;
  module_weaknesses: Array<{
    module: string;
    score: number;
    target: number;
    status: string;
    suggestion: string;
  }>;
  created_at: string;
}

export interface ReviewerFeedback {
  id?: string;
  project_id: string;
  reviewer_name: string;
  accuracy_score: number;
  relevance_score: number;
  consistency_score: number;
  quality_score: number;
  translation_score: number;
  camera_score: number;
  notes?: string;
  created_at?: string;
}

export interface DashboardSummary {
  project_id: string;
  title: string;
  genre: string;
  scene_count: number;
  character_count: number;
  location_count: number;
  shooting_days: number;
  estimated_budget: number;
  currency_symbol: string;
  production_readiness: number;
  ai_quality_score: number;
  continuity_warning_count: number;
  recent_generations: Array<{ step: string; status: string; updated: string }>;
  model_used: string;
  is_demo_mode: boolean;
}

export interface GenerationJob {
  job_id: string;
  project_id: string;
  job_type: string;
  status: "queued" | "processing" | "completed" | "failed";
  current_step: number;
  total_steps: number;
  progress_percentage: number;
  message: string;
  error_message?: string;
  result_payload?: Record<string, unknown>;
}

export interface AssistantMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  model_used?: string | null;
  provider?: string | null;
  used_fallback: boolean;
  usage: Record<string, number>;
  metadata_info: Record<string, unknown>;
  status: "streaming" | "completed" | "failed";
  created_at: string;
}

export interface AssistantConversationSummary {
  id: string;
  project_id?: string | null;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface AssistantConversation extends AssistantConversationSummary {
  messages: AssistantMessage[];
}

export interface AssistantMessageSendResponse {
  conversation: AssistantConversationSummary;
  user_message: AssistantMessage;
  assistant_message: AssistantMessage;
}

export interface ProductionActionResponse {
  requires_confirmation: boolean;
  message: string;
  job?: GenerationJob;
}
