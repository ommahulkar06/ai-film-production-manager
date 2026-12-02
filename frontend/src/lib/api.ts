import {
  Project,
  Script,
  Scene,
  SceneUpdate,
  BreakdownResult,
  Budget,
  BudgetCalculateInput,
  BudgetSuggestions,
  DashboardSummary,
  GlobalDashboard,
  HealthStatus,
  PackReadiness,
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

async function errorMessage(res: Response): Promise<string> {
  const text = await res.text();
  try {
    const parsed = JSON.parse(text);
    if (typeof parsed?.detail === "string") return parsed.detail;
    if (Array.isArray(parsed?.detail)) {
      return parsed.detail
        .map((item: { msg?: string; loc?: string[] }) => item.msg || item.loc?.join("."))
        .filter(Boolean)
        .join("; ");
    }
  } catch {
    // fall through to raw text
  }
  return text || `Request failed with status ${res.status}`;
}

export async function fetchJson<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {})
    }
  });
  if (!res.ok) {
    throw new Error(await errorMessage(res));
  }
  return await res.json();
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
    const res = await fetch(`${API_BASE}/projects/${id}`, { method: "DELETE" });
    if (!res.ok && res.status !== 204) {
      throw new Error(await errorMessage(res));
    }
  },

  async getDashboard(id: string): Promise<DashboardSummary> {
    return fetchJson<DashboardSummary>(`/projects/${id}/dashboard`);
  },

  async getGlobalDashboard(): Promise<GlobalDashboard> {
    return fetchJson<GlobalDashboard>("/dashboard");
  },

  async getHealth(): Promise<HealthStatus> {
    return fetchJson<HealthStatus>("/health");
  },

  // Screenplay
  async getScript(id: string): Promise<Script> {
    return fetchJson<Script>(`/projects/${id}/scripts`);
  },

  async submitScriptText(
    id: string,
    content: string,
    sourceType: string = "text"
  ): Promise<Script> {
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
      throw new Error(await errorMessage(res));
    }
    return await res.json();
  },

  // Screen Breakdown
  async getScenes(id: string): Promise<Scene[]> {
    return fetchJson<Scene[]>(`/projects/${id}/scenes`);
  },

  async runBreakdown(id: string): Promise<BreakdownResult> {
    return fetchJson<BreakdownResult>(`/projects/${id}/breakdown`, {
      method: "POST"
    });
  },

  async updateScene(id: string, sceneId: string, data: SceneUpdate): Promise<Scene> {
    return fetchJson<Scene>(`/projects/${id}/scenes/${sceneId}`, {
      method: "PUT",
      body: JSON.stringify(data)
    });
  },

  async deleteScene(id: string, sceneId: string): Promise<void> {
    const res = await fetch(`${API_BASE}/projects/${id}/scenes/${sceneId}`, {
      method: "DELETE"
    });
    if (!res.ok && res.status !== 204) {
      throw new Error(await errorMessage(res));
    }
  },

  // Budget Estimator
  async getBudget(id: string): Promise<Budget> {
    return fetchJson<Budget>(`/projects/${id}/budget`);
  },

  async calculateBudget(id: string, data: BudgetCalculateInput): Promise<Budget> {
    return fetchJson<Budget>(`/projects/${id}/budget`, {
      method: "POST",
      body: JSON.stringify(data)
    });
  },

  async addBudgetItem(
    id: string,
    data: {
      category: string;
      item_name: string;
      quantity: number;
      unit: string;
      unit_rate: number;
      notes?: string;
    }
  ): Promise<Budget> {
    return fetchJson<Budget>(`/projects/${id}/budget/items`, {
      method: "POST",
      body: JSON.stringify(data)
    });
  },

  async deleteBudgetItem(id: string, itemId: string): Promise<Budget> {
    return fetchJson<Budget>(`/projects/${id}/budget/items/${itemId}`, {
      method: "DELETE"
    });
  },

  async getBudgetSuggestions(id: string): Promise<BudgetSuggestions> {
    return fetchJson<BudgetSuggestions>(`/projects/${id}/budget/suggestions`, {
      method: "POST"
    });
  },

  // Final Production Pack
  async getPackReadiness(id: string): Promise<PackReadiness> {
    return fetchJson<PackReadiness>(`/projects/${id}/production-pack/readiness`);
  },

  async triggerProductionPack(id: string): Promise<GenerationJob> {
    return fetchJson<GenerationJob>(`/projects/${id}/production-pack`, {
      method: "POST"
    });
  },

  async getJobStatus(jobId: string): Promise<GenerationJob> {
    return fetchJson<GenerationJob>(`/jobs/${jobId}`);
  },

  // FilmGPT Assistant
  async getConversations(): Promise<AssistantConversationSummary[]> {
    return fetchJson<AssistantConversationSummary[]>("/assistant/conversations");
  },

  async createConversation(
    data: { title?: string; project_id?: string | null } = {}
  ): Promise<AssistantConversation> {
    return fetchJson<AssistantConversation>("/assistant/conversations", {
      method: "POST",
      body: JSON.stringify(data)
    });
  },

  async getConversation(id: string): Promise<AssistantConversation> {
    return fetchJson<AssistantConversation>(`/assistant/conversations/${id}`);
  },

  async renameConversation(
    id: string,
    title: string
  ): Promise<AssistantConversationSummary> {
    return fetchJson<AssistantConversationSummary>(`/assistant/conversations/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ title })
    });
  },

  async deleteConversation(id: string): Promise<void> {
    const res = await fetch(`${API_BASE}/assistant/conversations/${id}`, {
      method: "DELETE"
    });
    if (!res.ok && res.status !== 204) {
      throw new Error(await errorMessage(res));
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
    const res = await fetch(
      `${API_BASE}/assistant/conversations/${conversationId}/messages/stream`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content, project_id: projectId || null }),
        signal
      }
    );
    if (!res.ok) {
      throw new Error(await errorMessage(res));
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

  async requestProductionPackConfirmation(
    projectId: string
  ): Promise<ProductionActionResponse> {
    return fetchJson<ProductionActionResponse>("/assistant/actions/production-pack", {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, confirm: false })
    });
  },

  // Export URLs
  getExportPdfUrl(id: string): string {
    return `${API_BASE}/projects/${id}/export/pdf`;
  },

  getExportJsonUrl(id: string): string {
    return `${API_BASE}/projects/${id}/export/json`;
  },

  getBudgetExportJsonUrl(id: string): string {
    return `${API_BASE}/projects/${id}/budget/export/json`;
  }
};
