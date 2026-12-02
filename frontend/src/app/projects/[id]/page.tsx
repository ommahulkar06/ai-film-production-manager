"use client";

import React, { Suspense, use, useCallback, useEffect, useState } from "react";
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(
    async (showSpinner: boolean) => {
      if (showSpinner) setLoading(true);
      setError(null);
      const [projectRes, dashboardRes, scriptRes, scenesRes, budgetRes, readinessRes] =
        await Promise.allSettled([
          api.getProject(projectId),
          api.getDashboard(projectId),
          api.getScript(projectId),
          api.getScenes(projectId),
          api.getBudget(projectId),
          api.getPackReadiness(projectId)
        ]);

      if (projectRes.status === "rejected") {
        setError(
          projectRes.reason instanceof Error ? projectRes.reason.message : "Project could not be loaded."
        );
        setProject(null);
        setLoading(false);
        return;
      }

      setProject(projectRes.value);
      setDashboard(dashboardRes.status === "fulfilled" ? dashboardRes.value : null);
      setScript(scriptRes.status === "fulfilled" ? scriptRes.value : null);
      setScenes(scenesRes.status === "fulfilled" ? scenesRes.value : []);
      setBudget(budgetRes.status === "fulfilled" ? budgetRes.value : null);
      setReadiness(readinessRes.status === "fulfilled" ? readinessRes.value : null);
      setLoading(false);
    },
    [projectId]
  );

  useEffect(() => {
    loadData(true);
  }, [loadData]);

  const refreshWorkspace = useCallback(async () => {
    const [projectRes, dashboardRes, readinessRes] = await Promise.allSettled([
      api.getProject(projectId),
      api.getDashboard(projectId),
      api.getPackReadiness(projectId)
    ]);
    if (projectRes.status === "fulfilled") setProject(projectRes.value);
    if (dashboardRes.status === "fulfilled") setDashboard(dashboardRes.value);
    if (readinessRes.status === "fulfilled") setReadiness(readinessRes.value);
  }, [projectId]);

  if (loading) {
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
          onTabChange={(tab) => setActiveTab(normalizeTab(tab))}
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
              onSwitchTab={(tab) => setActiveTab(normalizeTab(tab))}
            />
          )}

          {activeTab === "breakdown" && (
            <ScenesTab
              projectId={project.id}
              script={script}
              scenes={scenes}
              onScriptChanged={(saved) => setScript(saved)}
              onScenesChanged={(nextScenes) => setScenes(nextScenes)}
              onDataChanged={refreshWorkspace}
            />
          )}

          {activeTab === "budget" && (
            <BudgetTab
              projectId={project.id}
              budget={budget}
              onBudgetChanged={(nextBudget) => setBudget(nextBudget)}
              onDataChanged={refreshWorkspace}
            />
          )}

          {activeTab === "pack" && (
            <ExportTab
              projectId={project.id}
              readiness={readiness}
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
