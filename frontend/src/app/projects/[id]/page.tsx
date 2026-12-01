"use client";

import React, { useEffect, useState, use, Suspense } from "react";
import { useSearchParams } from "next/navigation";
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

function ProjectDetailContent({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const projectId = resolvedParams.id;
  const searchParams = useSearchParams();
  const initialTab = searchParams.get("tab") || "overview";

  const [activeTab, setActiveTab] = useState<string>(initialTab);
  const [project, setProject] = useState<Project | null>(null);
  const [dashboardSummary, setDashboardSummary] = useState<DashboardSummary | null>(null);
  const [isPipelineOpen, setIsPipelineOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  // Modules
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

  const loadData = async () => {
    try {
      const proj = await api.getProject(projectId);
      setProject(proj);

      const [dash, scr, scs, cam, bud, sch, cc, eq, opt, fr, tr, ci, ev, rv] =
        await Promise.allSettled([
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
      console.error("Error loading project detail:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [projectId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#070a11] flex items-center justify-center text-slate-300">
        <div className="text-center space-y-3">
          <div className="h-10 w-10 border-2 border-sky-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs font-mono tracking-wider text-slate-400">Loading Project Workspace...</p>
        </div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="min-h-screen bg-[#070a11] flex items-center justify-center text-slate-400">
        <p>Project not found.</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#070a11] text-slate-100 flex flex-col">
      <Navbar currentProjectTitle={project.title} />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar
          projectId={project.id}
          activeTab={activeTab}
          onTabChange={(t) => setActiveTab(t)}
        />

        <main className="flex-1 p-6 overflow-y-auto max-w-7xl mx-auto w-full space-y-6">
          {activeTab === "overview" && (
            <OverviewTab
              project={project}
              dashboard={dashboardSummary}
              onOpenPipeline={() => setIsPipelineOpen(true)}
              onSwitchTab={(t) => setActiveTab(t)}
            />
          )}

          {activeTab === "script" && (
            <ScriptTab
              projectId={project.id}
              script={script}
              onScriptUpdated={(s) => setScript(s)}
              onOpenPipeline={() => setIsPipelineOpen(true)}
            />
          )}

          {activeTab === "scenes" && <ScenesTab scenes={scenes} />}

          {activeTab === "camera" && <CameraTab cameraPlan={cameraPlan} />}

          {activeTab === "storyboard" && (
            <StoryboardTab
              projectId={project.id}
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
              projectId={project.id}
              translations={translations}
              onTranslationsUpdated={(tr) => setTranslations(tr)}
            />
          )}

          {activeTab === "continuity" && (
            <ContinuityTab
              projectId={project.id}
              issues={continuityIssues}
              onIssuesUpdated={(iss) => setContinuityIssues(iss)}
            />
          )}

          {activeTab === "evaluation" && (
            <EvaluationTab
              projectId={project.id}
              evaluation={evaluation}
              reviews={reviews}
              onEvaluationUpdated={(ev) => setEvaluation(ev)}
              onReviewsUpdated={(rv) => setReviews(rv)}
            />
          )}

          {activeTab === "export" && (
            <ExportTab
              project={project}
              budget={budget}
              schedule={schedule}
              sceneCount={scenes.length}
            />
          )}
        </main>
      </div>

      <PipelineModal
        isOpen={isPipelineOpen}
        onClose={() => setIsPipelineOpen(false)}
        projectId={project.id}
        onCompleted={() => {
          setIsPipelineOpen(false);
          loadData();
        }}
      />
    </div>
  );
}

export default function ProjectDetailPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#070a11] flex items-center justify-center text-slate-300">
          <div className="text-center space-y-3">
            <div className="h-10 w-10 border-2 border-sky-500 border-t-transparent rounded-full animate-spin mx-auto" />
            <p className="text-xs font-mono tracking-wider text-slate-400">Loading Project Workspace...</p>
          </div>
        </div>
      }
    >
      <ProjectDetailContent params={params} />
    </Suspense>
  );
}
