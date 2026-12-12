"use client";

import React, { Suspense, use, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertTriangle, Loader2 } from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { OverviewTab } from "@/components/project/OverviewTab";
import { ScenesTab } from "@/components/project/ScenesTab";
import { BudgetTab } from "@/components/project/BudgetTab";
import { ExportTab } from "@/components/project/ExportTab";
import { api } from "@/lib/api";
import {
  Project,
  Script,
  Scene,
  Budget,
  DashboardSummary,
  PackReadiness
} from "@/types";

const TABS = ["overview", "breakdown", "budget", "pack"] as const;
type TabKey = (typeof TABS)[number];

const LEGACY_TABS: Record<string, TabKey> = {
  script: "breakdown",
  scenes: "breakdown",
  camera: "breakdown",
  storyboard: "breakdown",
  production: "overview",
  translations: "overview",
  continuity: "overview",
  evaluation: "overview",
  export: "pack"
};

type SupportKey = "dashboard" | "script" | "scenes" | "budget" | "readiness";
type SupportLoading = Record<SupportKey, boolean>;

const INITIAL_SUPPORT_LOADING: SupportLoading = {
  dashboard: true,
  script: true,
  scenes: true,
  budget: true,
  readiness: true
};

/** Non-critical workspace data must never block the project header indefinitely. */
const REQUEST_TIMEOUT_MS = 15_000;

function withTimeout<T>(request: Promise<T>, label: string, ms = REQUEST_TIMEOUT_MS): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => {
      reject(new Error(`${label} timed out. The backend may be waking up; try Refresh in a moment.`));
    }, ms);
    request.then(
      (value) => {
        window.clearTimeout(timer);
        resolve(value);
      },
      (error) => {
        window.clearTimeout(timer);
        reject(error);
      }
    );
  });
}

function normalizeTab(value: string | null): TabKey {
  if (!value) return "overview";
  if ((TABS as readonly string[]).includes(value)) return value as TabKey;
  return LEGACY_TABS[value] || "overview";
}

function ProjectDetailContent({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const projectId = resolvedParams.id;
  const searchParams = useSearchParams();

  const [activeTab, setActiveTab] = useState<TabKey>(normalizeTab(searchParams.get("tab")));
  const [project, setProject] = useState<Project | null>(null);
  const [dashboard, setDashboard] = useState<DashboardSummary | null>(null);
  const [script, setScript] = useState<Script | null>(null);
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [budget, setBudget] = useState<Budget | null>(null);
  const [readiness, setReadiness] = useState<PackReadiness | null>(null);
  const [projectLoading, setProjectLoading] = useState(true);
  const [supportLoading, setSupportLoading] = useState<SupportLoading>(INITIAL_SUPPORT_LOADING);
  const [error, setError] = useState<string | null>(null);

  const mountedRef = useRef(true);
  const activeProjectIdRef = useRef(projectId);
  const supportInFlightRef = useRef<Promise<void> | null>(null);
  const refreshInFlightRef = useRef<Promise<void> | null>(null);

  const markSupportLoaded = useCallback((key: SupportKey) => {
    if (!mountedRef.current) return;
    setSupportLoading((previous) =>
      previous[key] ? { ...previous, [key]: false } : previous
    );
  }, []);

  const isCurrentProject = useCallback(
    () => mountedRef.current && activeProjectIdRef.current === projectId,
    [projectId]
  );

  /**
   * Fetch the non-critical panels in parallel. Each request settles on its own,
   * so a slow or failing endpoint only affects its own section.
   */
  const loadSupportingData = useCallback(async () => {
    if (supportInFlightRef.current) return supportInFlightRef.current;

    const task = (async () => {
      const loadOne = async <T,>(
        key: SupportKey,
        label: string,
        request: Promise<T>,
        apply: (value: T) => void
      ) => {
        try {
          const value = await withTimeout(request, label);
          if (isCurrentProject()) apply(value);
        } catch {
          // The section keeps its local skeleton/value; the project page stays usable.
        } finally {
          if (isCurrentProject()) markSupportLoaded(key);
        }
      };

      await Promise.all([
        loadOne("dashboard", "Project dashboard", api.getDashboard(projectId), setDashboard),
        loadOne("script", "Screenplay", api.getScript(projectId), setScript),
        loadOne("scenes", "Scenes", api.getScenes(projectId), setScenes),
        loadOne("budget", "Budget", api.getBudget(projectId), setBudget),
        loadOne("readiness", "Pack readiness", api.getPackReadiness(projectId), setReadiness)
      ]);
    })();

    supportInFlightRef.current = task;
    try {
      await task;
    } finally {
      if (supportInFlightRef.current === task) supportInFlightRef.current = null;
    }
  }, [isCurrentProject, markSupportLoaded, projectId]);

  useEffect(() => {
    mountedRef.current = true;
    activeProjectIdRef.current = projectId;
    supportInFlightRef.current = null;
    refreshInFlightRef.current = null;

    let cancelled = false;
    setProject(null);
    setDashboard(null);
    setScript(null);
    setScenes([]);
    setBudget(null);
    setReadiness(null);
    setProjectLoading(true);
    setSupportLoading(INITIAL_SUPPORT_LOADING);
    setError(null);

    const loadProject = async () => {
      try {
        const loaded = await withTimeout(api.getProject(projectId), "Project");
        if (cancelled || !mountedRef.current || activeProjectIdRef.current !== projectId) return;
        setProject(loaded);
        setProjectLoading(false);
        // Render immediately, then hydrate the remaining tabs independently.
        void loadSupportingData();
      } catch (err) {
        if (cancelled || !mountedRef.current || activeProjectIdRef.current !== projectId) return;
        setError(err instanceof Error ? err.message : "Project could not be loaded.");
        setProject(null);
        setProjectLoading(false);
      }
    };

    void loadProject();

    return () => {
      cancelled = true;
      mountedRef.current = false;
    };
  }, [loadSupportingData, projectId]);

  /**
   * Refresh only the shared status panels after a mutation. Child tabs already
   * own their local lists, so this avoids refetching every artifact. Concurrent
   * callers share one in-flight request and wait for the initial load first.
   */
  const refreshWorkspace = useCallback(async () => {
    if (refreshInFlightRef.current) return refreshInFlightRef.current;

    const task = (async () => {
      const initialLoad = supportInFlightRef.current;
      if (initialLoad) await initialLoad;

      const [projectRes, dashboardRes, readinessRes] = await Promise.allSettled([
        withTimeout(api.getProject(projectId), "Project"),
        withTimeout(api.getDashboard(projectId), "Project dashboard"),
        withTimeout(api.getPackReadiness(projectId), "Pack readiness")
      ]);
      if (!isCurrentProject()) return;

      if (projectRes.status === "fulfilled") setProject(projectRes.value);
      if (dashboardRes.status === "fulfilled") setDashboard(dashboardRes.value);
      if (readinessRes.status === "fulfilled") setReadiness(readinessRes.value);
      markSupportLoaded("dashboard");
      markSupportLoaded("readiness");
    })();

    refreshInFlightRef.current = task;
    try {
      await task;
    } finally {
      if (refreshInFlightRef.current === task) refreshInFlightRef.current = null;
    }
  }, [isCurrentProject, markSupportLoaded, projectId]);

  if (projectLoading && !project) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#070a11] text-slate-300">
        <div className="space-y-3 text-center">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-2 border-sky-500 border-t-transparent" />
          <p className="font-mono text-xs tracking-wider text-slate-400">Loading project workspace…</p>
        </div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#070a11] px-6 text-slate-300">
        <div className="max-w-md space-y-3 rounded-xl border border-rose-900/60 bg-rose-950/20 p-6 text-center">
          <AlertTriangle className="mx-auto h-8 w-8 text-rose-400" />
          <p className="text-sm font-semibold text-white">Project not available</p>
          <p className="text-xs text-slate-400">{error || "The project could not be loaded."}</p>
          <a
            href="/projects"
            className="inline-flex items-center rounded-lg bg-sky-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
          >
            Back to projects
          </a>
        </div>
      </div>
    );
  }

  const switchTab = (tab: string) => setActiveTab(normalizeTab(tab));

  return (
    <div className="flex min-h-screen flex-col bg-[#070a11] text-slate-100">
      <Navbar
        currentProjectTitle={project.title}
        isDemoMode={readiness?.demo_mode}
      />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          projectId={project.id}
          activeTab={activeTab}
          onTabChange={switchTab}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 space-y-6 overflow-y-auto p-6">
          {error && (
            <div className="flex items-start gap-2 rounded-xl border border-rose-900/60 bg-rose-950/30 p-3 text-xs text-rose-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div className="space-y-1">
                <p className="font-semibold">Workspace error</p>
                <p>{error}</p>
              </div>
            </div>
          )}

          {activeTab === "overview" && (
            <OverviewTab
              project={project}
              dashboard={dashboard}
              readiness={readiness}
              dashboardLoading={supportLoading.dashboard}
              readinessLoading={supportLoading.readiness}
              onSwitchTab={switchTab}
            />
          )}

          {activeTab === "breakdown" && (
            <ScenesTab
              projectId={project.id}
              script={script}
              scenes={scenes}
              loading={supportLoading.script || supportLoading.scenes}
              onScriptChanged={(saved) => setScript(saved)}
              onScenesChanged={(nextScenes) => setScenes(nextScenes)}
              onDataChanged={refreshWorkspace}
            />
          )}

          {activeTab === "budget" && (
            <BudgetTab
              projectId={project.id}
              budget={budget}
              loading={supportLoading.budget}
              onBudgetChanged={(nextBudget) => setBudget(nextBudget)}
              onDataChanged={refreshWorkspace}
            />
          )}

          {activeTab === "pack" && (
            <ExportTab
              projectId={project.id}
              readiness={readiness}
              loading={supportLoading.readiness}
              onSwitchTab={switchTab}
              onRefresh={async () => {
                await refreshWorkspace();
              }}
            />
          )}
        </main>
      </div>
    </div>
  );
}

export default function ProjectDetailPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[#070a11] text-slate-300">
          <div className="space-y-3 text-center">
            <Loader2 className="mx-auto h-8 w-8 animate-spin text-sky-400" />
            <p className="font-mono text-xs tracking-wider text-slate-400">Loading project workspace…</p>
          </div>
        </div>
      }
    >
      <ProjectDetailContent params={params} />
    </Suspense>
  );
}
