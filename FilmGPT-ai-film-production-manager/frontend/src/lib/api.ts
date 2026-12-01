import {
  Project,
  Script,
  Scene,
  Shot,
  Budget,
  Schedule,
  CastMember,
  CrewMember,
  EquipmentItem,
  StoryboardFrame,
  Translation,
  ContinuityIssue,
  OptimizationRecommendation,
  EvaluationRun,
  ReviewerFeedback,
  DashboardSummary,
  GenerationJob,
  AssistantConversation,
  AssistantConversationSummary,
  AssistantMessageSendResponse,
  ProductionActionResponse
} from "@/types";
const rawBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const API_BASE = rawBase.replace(/\/+$/, "");

export function getApiBase(): string {
  return API_BASE;
}

export async function fetchJson<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  try {
    const res = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options?.headers || {})
      }
    });
    if (!res.ok) {
      const errText = await res.text();
      throw new Error(`API error (${res.status}): ${errText}`);
    }
    return await res.json();
  } catch (err: any) {
    console.warn(`Fetch to ${url} failed:`, err.message);
    throw err;
  }
}

export const api = {
  // Projects
  async getProjects(): Promise<Project[]> {
    return fetchJson<Project[]>("/projects");
  },

  async getProject(id: string): Promise<Project> {
    return fetchJson<Project>(`/projects/${id}`);
  },

  async createProject(data: Partial<Project>): Promise<Project> {
    return fetchJson<Project>("/projects", {
      method: "POST",
      body: JSON.stringify(data)
    });
  },

  async updateProject(id: string, data: Partial<Project>): Promise<Project> {
    return fetchJson<Project>(`/projects/${id}`, {
      method: "PUT",
      body: JSON.stringify(data)
    });
  },

  async deleteProject(id: string): Promise<void> {
    await fetch(`${API_BASE}/projects/${id}`, { method: "DELETE" });
  },

  async getDashboard(id: string): Promise<DashboardSummary> {
    return fetchJson<DashboardSummary>(`/projects/${id}/dashboard`);
  },

  // Scripts
  async getScript(id: string): Promise<Script> {
    return fetchJson<Script>(`/projects/${id}/scripts`);
  },

  async submitScriptText(id: string, content: string, sourceType: string = "text"): Promise<Script> {
    return fetchJson<Script>(`/projects/${id}/scripts`, {
      method: "POST",
      body: JSON.stringify({ content, source_type: sourceType })
    });
  },

  async uploadScriptFile(id: string, file: File): Promise<Script> {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("source_type", "upload_file");

    const res = await fetch(`${API_BASE}/projects/${id}/scripts/upload`, {
      method: "POST",
      body: formData
    });
    if (!res.ok) {
      throw new Error(`File upload failed with status ${res.status}`);
    }
    return await res.json();
  },

  async enhanceScript(id: string, instructions?: string): Promise<Script> {
    return fetchJson<Script>(`/projects/${id}/enhance`, {
      method: "POST",
      body: JSON.stringify({ instructions })
    });
  },

  async analyzeScript(id: string): Promise<any> {
    return fetchJson<any>(`/projects/${id}/analyze`, {
      method: "POST"
    });
  },

  // Scenes & Camera
  async getScenes(id: string): Promise<Scene[]> {
    return fetchJson<Scene[]>(`/projects/${id}/scenes`);
  },

  async getCameraPlan(id: string): Promise<any[]> {
    return fetchJson<any[]>(`/projects/${id}/camera-plan`);
  },

  // Budget
  async getBudget(id: string): Promise<Budget> {
    return fetchJson<Budget>(`/projects/${id}/budget`);
  },

  // Schedule & Cast/Crew
  async getSchedule(id: string): Promise<Schedule> {
    return fetchJson<Schedule>(`/projects/${id}/schedule`);
  },

  async getCastCrew(id: string): Promise<{ cast: CastMember[]; crew: CrewMember[] }> {
    return fetchJson<{ cast: CastMember[]; crew: CrewMember[] }>(`/projects/${id}/cast-crew`);
  },

  async getEquipment(id: string): Promise<EquipmentItem[]> {
    return fetchJson<EquipmentItem[]>(`/projects/${id}/equipment`);
  },

  async getOptimizations(id: string): Promise<OptimizationRecommendation[]> {
    return fetchJson<OptimizationRecommendation[]>(`/projects/${id}/optimize`);
  },

  // Translations
  async getTranslations(id: string): Promise<Translation[]> {
    return fetchJson<Translation[]>(`/projects/${id}/translations`);
  },

  async generateTranslation(id: string, targetLanguage: string): Promise<Translation> {
    return fetchJson<Translation>(`/projects/${id}/translations`, {
      method: "POST",
      body: JSON.stringify({ target_language: targetLanguage })
    });
  },

  // Storyboard
  async getStoryboard(id: string): Promise<StoryboardFrame[]> {
    return fetchJson<StoryboardFrame[]>(`/projects/${id}/storyboard`);
  },

  async regenerateStoryboardFrame(id: string, frameId: string): Promise<StoryboardFrame> {
    return fetchJson<StoryboardFrame>(`/projects/${id}/storyboard/regenerate/${frameId}`, {
      method: "POST"
    });
  },

  async deleteStoryboardFrame(id: string, frameId: string): Promise<void> {
    await fetch(`${API_BASE}/projects/${id}/storyboard/${frameId}`, { method: "DELETE" });
  },

  // Continuity
  async getContinuity(id: string): Promise<ContinuityIssue[]> {
    return fetchJson<ContinuityIssue[]>(`/projects/${id}/continuity`);
  },

  async auditContinuity(id: string): Promise<ContinuityIssue[]> {
    return fetchJson<ContinuityIssue[]>(`/projects/${id}/continuity`, {
      method: "POST"
    });
  },

  async resolveContinuity(id: string, issueId: string): Promise<ContinuityIssue> {
    return fetchJson<ContinuityIssue>(`/projects/${id}/continuity/${issueId}/resolve`, {
      method: "PUT"
    });
  },

  // Evaluation & Review
  async getEvaluation(id: string): Promise<EvaluationRun> {
    return fetchJson<EvaluationRun>(`/projects/${id}/evaluation`);
  },

  async runEvaluation(id: string): Promise<EvaluationRun> {
    return fetchJson<EvaluationRun>(`/projects/${id}/evaluation/run`, {
      method: "POST"
    });
  },

  async getReviews(id: string): Promise<ReviewerFeedback[]> {
    return fetchJson<ReviewerFeedback[]>(`/projects/${id}/reviews`);
  },

  async submitReview(id: string, data: Partial<ReviewerFeedback>): Promise<ReviewerFeedback> {
    return fetchJson<ReviewerFeedback>(`/projects/${id}/reviews`, {
      method: "POST",
      body: JSON.stringify(data)
    });
  },

  // Pipeline Runner (1-Click)
  async triggerProductionPack(id: string): Promise<GenerationJob> {
    return fetchJson<GenerationJob>(`/projects/${id}/production-pack`, {
      method: "POST"
    });
  },

  async getJobStatus(jobId: string): Promise<GenerationJob> {
    return fetchJson<GenerationJob>(`/jobs/${jobId}`);
  },

  // RAG Search
  async searchRAG(query: string, category?: string): Promise<any[]> {
    return fetchJson<any[]>("/rag/search", {
      method: "POST",
      body: JSON.stringify({ query, category, top_k: 4 })
    });
  },

  // FilmGPT Assistant
  async getConversations(): Promise<AssistantConversationSummary[]> {
    return fetchJson<AssistantConversationSummary[]>("/assistant/conversations");
  },

  async createConversation(data: { title?: string; project_id?: string | null } = {}): Promise<AssistantConversation> {
    return fetchJson<AssistantConversation>("/assistant/conversations", {
      method: "POST",
      body: JSON.stringify(data)
    });
  },

  async getConversation(id: string): Promise<AssistantConversation> {
    return fetchJson<AssistantConversation>(`/assistant/conversations/${id}`);
  },

  async renameConversation(id: string, title: string): Promise<AssistantConversationSummary> {
    return fetchJson<AssistantConversationSummary>(`/assistant/conversations/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ title })
    });
  },

  async deleteConversation(id: string): Promise<void> {
    const res = await fetch(`${API_BASE}/assistant/conversations/${id}`, { method: "DELETE" });
    if (!res.ok && res.status !== 204) {
      throw new Error(`Failed to delete conversation (${res.status})`);
    }
  },

  async sendAssistantMessage(
    conversationId: string,
    content: string,
    projectId?: string | null
  ): Promise<AssistantMessageSendResponse> {
    return fetchJson<AssistantMessageSendResponse>(
      `/assistant/conversations/${conversationId}/messages`,
      {
        method: "POST",
        body: JSON.stringify({ content, project_id: projectId || null })
      }
    );
  },

  async streamAssistantMessage(
    conversationId: string,
    content: string,
    projectId?: string | null,
    signal?: AbortSignal
  ): Promise<Response> {
    const res = await fetch(`${API_BASE}/assistant/conversations/${conversationId}/messages/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, project_id: projectId || null }),
      signal
    });
    if (!res.ok) {
      const detail = await res.text();
      throw new Error(`Assistant stream failed (${res.status}): ${detail}`);
    }
    return res;
  },

  async regenerateAssistantMessage(
    conversationId: string,
    projectId?: string | null
  ): Promise<AssistantMessageSendResponse> {
    return fetchJson<AssistantMessageSendResponse>(
      `/assistant/conversations/${conversationId}/regenerate`,
      {
        method: "POST",
        body: JSON.stringify({ project_id: projectId || null })
      }
    );
  },

  async confirmProductionPack(projectId: string): Promise<ProductionActionResponse> {
    return fetchJson<ProductionActionResponse>("/assistant/actions/production-pack", {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, confirm: true })
    });
  },

  async requestProductionPackConfirmation(projectId: string): Promise<ProductionActionResponse> {
    return fetchJson<ProductionActionResponse>("/assistant/actions/production-pack", {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, confirm: false })
    });
  },

  // Export URLs
  getExportPdfUrl(id: string): string {
    return `${API_BASE}/projects/${id}/export/pdf`;
  },

  getExportDocxUrl(id: string): string {
    return `${API_BASE}/projects/${id}/export/docx`;
  },

  getExportZipUrl(id: string): string {
    return `${API_BASE}/projects/${id}/export/zip`;
  }
};
