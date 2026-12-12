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

export type SceneUpdate = Partial<
  Pick<
    Scene,
    | "heading"
    | "int_ext"
    | "location_name"
    | "time_of_day"
    | "duration_estimate"
    | "action_description"
    | "dialogue_summary"
    | "characters"
    | "extras"
    | "props"
    | "wardrobe"
    | "vehicles"
    | "lighting_needs"
    | "sound_needs"
    | "vfx"
    | "sfx"
    | "makeup"
    | "difficulty"
    | "special_equipment"
    | "weather"
    | "continuity_requirements"
  >
>;

export interface BreakdownResult {
  project_id: string;
  scene_count: number;
  character_count: number;
  location_count: number;
  model_used: string;
  provider: string;
  demo_mode: boolean;
  used_fallback: boolean;
  scenes: Scene[];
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

export interface BudgetCalculateInput {
  shooting_days?: number;
  lead_actors_count?: number;
  supporting_actors_count?: number;
  locations_count?: number;
  crew_headcount?: number;
  contingency_percentage?: number;
}

export interface BudgetSuggestion {
  title: string;
  detail: string;
  estimated_savings?: string | null;
}

export interface BudgetSuggestions {
  suggestions: BudgetSuggestion[];
  model_used: string;
  provider: string;
  demo_mode: boolean;
}

export interface DashboardSummary {
  project_id: string;
  title: string;
  genre: string;
  status: string;
  scene_count: number;
  character_count: number;
  location_count: number;
  estimated_budget: number;
  currency_symbol: string;
  production_readiness: number;
  script_present: boolean;
  scenes_present: boolean;
  budget_present: boolean;
  updated_at: string;
}

export interface RecentProjectSummary {
  id: string;
  title: string;
  genre: string;
  status: string;
  production_readiness: number;
  scene_count: number;
  budget_total: number;
  currency_symbol: string;
  updated_at: string;
}

export interface RecentActivity {
  job_id: string;
  project_id: string;
  project_title: string;
  job_type: string;
  status: string;
  message: string;
  updated_at: string;
}

export interface GlobalDashboard {
  total_projects: number;
  total_scenes: number;
  total_budget: number;
  currency_symbol: string;
  ready_projects: number;
  draft_projects: number;
  recent_projects: RecentProjectSummary[];
  recent_activities: RecentActivity[];
  model_used: string;
  demo_mode: boolean;
}

export interface PackStep {
  key: string;
  label: string;
  complete: boolean;
  detail: string;
  action_tab?: string | null;
}

export interface PackReadiness {
  project_id: string;
  ready: boolean;
  steps: PackStep[];
  missing: string[];
  model_used: string;
  demo_mode: boolean;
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

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  demo_mode: boolean;
  llm_provider: string;
  llm_model: string;
  llm_fallback_model?: string;
  llm_configured: boolean;
  assistant_enabled: boolean;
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
