"use client";

import React, { useEffect, useState } from "react";
import { PlusCircle } from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { OverviewTab } from "@/components/project/OverviewTab";
import { ScriptTab } from "@/components/project/ScriptTab";
import { ScenesTab } from "@/components/project/ScenesTab";
import { CameraTab } from "@/components/project/CameraTab";
import { StoryboardTab } from "@/components/project/StoryboardTab";
import { BudgetTab } from "@/components/project/BudgetTab";
import { ProductionTab } from "@/components/project/ProductionTab";
import { TranslationsTab } from "@/components/project/TranslationsTab";
import { ContinuityTab } from "@/components/project/ContinuityTab";
import { EvaluationTab } from "@/components/project/EvaluationTab";
import { ExportTab } from "@/components/project/ExportTab";
import { PipelineModal } from "@/components/ui/PipelineModal";
import { api } from "@/lib/api";
import {
  Project,
  Script,
  Scene,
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
  DashboardSummary
} from "@/types";

export default function DashboardPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProject, setActiveProject] = useState<Project | null>(null);
  const [activeTab, setActiveTab] = useState<string>("overview");
  const [dashboardSummary, setDashboardSummary] = useState<DashboardSummary | null>(null);
  const [isPipelineOpen, setIsPipelineOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  // Module states
  const [script, setScript] = useState<Script | null>(null);
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [cameraPlan, setCameraPlan] = useState<any[]>([]);
  const [budget, setBudget] = useState<Budget | null>(null);
  const [schedule, setSchedule] = useState<Schedule | null>(null);
  const [cast, setCast] = useState<CastMember[]>([]);
  const [crew, setCrew] = useState<CrewMember[]>([]);
  const [equipment, setEquipment] = useState<EquipmentItem[]>([]);
  const [optimizations, setOptimizations] = useState<OptimizationRecommendation[]>([]);
  const [frames, setFrames] = useState<StoryboardFrame[]>([]);
  const [translations, setTranslations] = useState<Translation[]>([]);
  const [continuityIssues, setContinuityIssues] = useState<ContinuityIssue[]>([]);
  const [evaluation, setEvaluation] = useState<EvaluationRun | null>(null);
  const [reviews, setReviews] = useState<ReviewerFeedback[]>([]);

  const loadProjectData = async (projectId: string) => {
    try {
      const [
        dash,
        scr,
        scs,
        cam,
        bud,
        sch,
        cc,
        eq,
        opt,
        fr,
        tr,
        ci,
        ev,
        rv
      ] = await Promise.allSettled([
        api.getDashboard(projectId),
        api.getScript(projectId),
        api.getScenes(projectId),
        api.getCameraPlan(projectId),
        api.getBudget(projectId),
        api.getSchedule(projectId),
        api.getCastCrew(projectId),
        api.getEquipment(projectId),
        api.getOptimizations(projectId),
        api.getStoryboard(projectId),
        api.getTranslations(projectId),
        api.getContinuity(projectId),
        api.getEvaluation(projectId),
        api.getReviews(projectId)
      ]);

      if (dash.status === "fulfilled") setDashboardSummary(dash.value);
      if (scr.status === "fulfilled") setScript(scr.value);
      if (scs.status === "fulfilled") setScenes(scs.value);
      if (cam.status === "fulfilled") setCameraPlan(cam.value);
      if (bud.status === "fulfilled") setBudget(bud.value);
      if (sch.status === "fulfilled") setSchedule(sch.value);
      if (cc.status === "fulfilled") {
        setCast(cc.value.cast || []);
        setCrew(cc.value.crew || []);
      }
      if (eq.status === "fulfilled") setEquipment(eq.value);
      if (opt.status === "fulfilled") setOptimizations(opt.value);
      if (fr.status === "fulfilled") setFrames(fr.value);
      if (tr.status === "fulfilled") setTranslations(tr.value);
      if (ci.status === "fulfilled") setContinuityIssues(ci.value);
      if (ev.status === "fulfilled") setEvaluation(ev.value);
      if (rv.status === "fulfilled") setReviews(rv.value);
    } catch (e) {
      console.error("Error loading project modules:", e);
    }
  };

  useEffect(() => {
    async function init() {
      try {
        const list = await api.getProjects();
        setProjects(list);
        if (list.length > 0) {
          const first = list[0];
          setActiveProject(first);
          await loadProjectData(first.id);
        }
      } catch (err) {
        console.warn("Backend loading, using fallback demo state:", err);
      } finally {
        setLoading(false);
      }
    }
    init();
  }, []);

  const handlePipelineCompleted = async () => {
    setIsPipelineOpen(false);
    if (activeProject) {
      await loadProjectData(activeProject.id);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#070a11] flex items-center justify-center text-slate-300">
        <div className="text-center space-y-3">
          <div className="h-10 w-10 border-2 border-sky-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs font-mono tracking-wider text-slate-400">Loading AI Film Production Workspace...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#070a11] text-slate-100 flex flex-col">
      <Navbar currentProjectTitle={activeProject?.title} isDemoMode={true} />

      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar */}
        <Sidebar
          projectId={activeProject?.id}
          activeTab={activeTab}
          onTabChange={(tab) => setActiveTab(tab)}
        />

        {/* Main Content Area */}
        <main className="flex-1 p-6 overflow-y-auto max-w-7xl mx-auto w-full space-y-6">
          {/* Project Switcher Bar if multiple projects exist */}
          {projects.length > 1 && (
            <div className="flex items-center space-x-2 text-xs overflow-x-auto pb-1">
              <span className="text-slate-400 uppercase font-mono text-[10px]">Switch Project:</span>
              {projects.map((p) => (
                <button
                  key={p.id}
                  onClick={() => {
                    setActiveProject(p);
                    loadProjectData(p.id);
                  }}
                  className={`px-3 py-1 rounded-md transition-colors ${
                    activeProject?.id === p.id
                      ? "bg-sky-500/20 text-sky-300 border border-sky-500/40 font-semibold"
                      : "bg-slate-900 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {p.title}
                </button>
              ))}
            </div>
          )}

          {/* Tab Views */}
          {activeProject && (
            <>
              {activeTab === "overview" && (
                <OverviewTab
                  project={activeProject}
                  dashboard={dashboardSummary}
                  onOpenPipeline={() => setIsPipelineOpen(true)}
                  onSwitchTab={(t) => setActiveTab(t)}
                />
              )}

              {activeTab === "script" && (
                <ScriptTab
                  projectId={activeProject.id}
                  script={script}
                  onScriptUpdated={(s) => setScript(s)}
                  onOpenPipeline={() => setIsPipelineOpen(true)}
                />
              )}

              {activeTab === "scenes" && <ScenesTab scenes={scenes} />}

              {activeTab === "camera" && <CameraTab cameraPlan={cameraPlan} />}

              {activeTab === "storyboard" && (
                <StoryboardTab
                  projectId={activeProject.id}
                  frames={frames}
                  onFrameUpdated={(fr) => setFrames(fr)}
                />
              )}

              {activeTab === "budget" && <BudgetTab budget={budget} />}

              {activeTab === "production" && (
                <ProductionTab
                  schedule={schedule}
                  cast={cast}
                  crew={crew}
                  equipment={equipment}
                  optimizations={optimizations}
                />
              )}

              {activeTab === "translations" && (
                <TranslationsTab
                  projectId={activeProject.id}
                  translations={translations}
                  onTranslationsUpdated={(tr) => setTranslations(tr)}
                />
              )}

              {activeTab === "continuity" && (
                <ContinuityTab
                  projectId={activeProject.id}
                  issues={continuityIssues}
                  onIssuesUpdated={(iss) => setContinuityIssues(iss)}
                />
              )}

              {activeTab === "evaluation" && (
                <EvaluationTab
                  projectId={activeProject.id}
                  evaluation={evaluation}
                  reviews={reviews}
                  onEvaluationUpdated={(ev) => setEvaluation(ev)}
                  onReviewsUpdated={(rv) => setReviews(rv)}
                />
              )}

              {activeTab === "export" && (
                <ExportTab
                  project={activeProject}
                  budget={budget}
                  schedule={schedule}
                  sceneCount={scenes.length}
                />
              )}
            </>
          )}

          {!activeProject && (
            <div className="flex flex-col items-center justify-center min-h-[400px] border border-dashed border-slate-800 rounded-xl p-8 text-center space-y-4">
              <div className="h-12 w-12 rounded-full bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
                <PlusCircle className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <h3 className="text-lg font-semibold text-white">No Film Project Selected</h3>
                <p className="text-sm text-slate-400 max-w-md">
                  Select a project from the library or create a new production package to start script breakdown and scheduling.
                </p>
              </div>
              <a
                href="/projects/new"
                className="px-4 py-2 bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs rounded-lg transition-colors shadow-lg shadow-sky-500/20"
              >
                Create New Project
              </a>
            </div>
          )}
        </main>
      </div>

      {/* 10-Step Pipeline Modal */}
      {activeProject && (
        <PipelineModal
          isOpen={isPipelineOpen}
          onClose={() => setIsPipelineOpen(false)}
          projectId={activeProject.id}
          onCompleted={handlePipelineCompleted}
        />
      )}
    </div>
  );
}
