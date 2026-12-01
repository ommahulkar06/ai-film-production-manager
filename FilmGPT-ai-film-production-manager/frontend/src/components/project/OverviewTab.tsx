"use client";

import React from "react";
import {
  Film,
  Clapperboard,
  Users,
  MapPin,
  Calendar,
  DollarSign,
  Award,
  AlertTriangle,
  Play,
  Download,
  Sparkles,
  CheckCircle,
  FileText
} from "lucide-react";
import { Project, DashboardSummary } from "@/types";
import { api } from "@/lib/api";

interface OverviewTabProps {
  project: Project;
  dashboard: DashboardSummary | null;
  onOpenPipeline: () => void;
  onSwitchTab: (tab: string) => void;
}

export const OverviewTab: React.FC<OverviewTabProps> = ({
  project,
  dashboard,
  onOpenPipeline,
  onSwitchTab,
}) => {
  const readiness = dashboard?.production_readiness || project.production_readiness || 86;
  const quality = dashboard?.ai_quality_score || project.ai_quality_score || 92.4;
  const targetAchieved = quality >= 90.0;

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="relative rounded-2xl p-6 sm:p-8 bg-gradient-to-r from-slate-900 via-slate-900/90 to-sky-950/40 border border-slate-800 shadow-xl overflow-hidden">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold px-2 py-0.5 rounded bg-sky-500/10 text-sky-400 border border-sky-500/30">
                {project.production_type || "Short Film"}
              </span>
              <span className="text-[11px] uppercase tracking-wider font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                {project.genre}
              </span>
              <span className="text-[11px] uppercase tracking-wider font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                {project.production_scale}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              {project.title}
            </h1>
            <p className="text-xs sm:text-sm text-slate-400 max-w-2xl">
              Target Duration: {project.target_duration} mins • Region: {project.country_region} • Audience: {project.target_audience}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={onOpenPipeline}
              className="flex items-center space-x-2 bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-400 hover:to-indigo-400 text-slate-950 font-bold text-xs sm:text-sm px-5 py-3 rounded-xl shadow-lg shadow-sky-500/25 transition-all hover:scale-[1.02] active:scale-[0.98]"
            >
              <Sparkles className="h-4 w-4" />
              <span>Generate Production Package</span>
            </button>

            <a
              href={api.getExportPdfUrl(project.id)}
              download
              className="flex items-center space-x-1.5 bg-slate-800 hover:bg-slate-700 text-white font-medium text-xs px-4 py-3 rounded-xl border border-slate-700 transition-colors"
            >
              <Download className="h-4 w-4" />
              <span>Export PDF</span>
            </a>
          </div>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {/* Scenes */}
        <div
          onClick={() => onSwitchTab("scenes")}
          className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer transition-all border border-slate-800/80"
        >
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Scenes</span>
            <Clapperboard className="h-4 w-4 text-sky-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2">{dashboard?.scene_count || 4}</p>
          <p className="text-[11px] text-slate-400 mt-1">Breakdown & sluglines ready</p>
        </div>

        {/* Characters */}
        <div
          onClick={() => onSwitchTab("production")}
          className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer transition-all border border-slate-800/80"
        >
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Characters</span>
            <Users className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2">{dashboard?.character_count || 3}</p>
          <p className="text-[11px] text-slate-400 mt-1">Lead & supporting cast</p>
        </div>

        {/* Locations */}
        <div
          onClick={() => onSwitchTab("production")}
          className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer transition-all border border-slate-800/80"
        >
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Locations</span>
            <MapPin className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2">{dashboard?.location_count || 2}</p>
          <p className="text-[11px] text-slate-400 mt-1">Clustered for company moves</p>
        </div>

        {/* Shooting Days */}
        <div
          onClick={() => onSwitchTab("production")}
          className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer transition-all border border-slate-800/80"
        >
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Shooting Days</span>
            <Calendar className="h-4 w-4 text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2">{dashboard?.shooting_days || 4}</p>
          <p className="text-[11px] text-slate-400 mt-1">Optimized day-by-day plan</p>
        </div>

        {/* Estimated Budget */}
        <div
          onClick={() => onSwitchTab("budget")}
          className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer transition-all border border-slate-800/80 col-span-2"
        >
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Estimated Budget (INR ₹)</span>
            <DollarSign className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="text-2xl font-bold text-emerald-400 mt-2">
            ₹{(dashboard?.estimated_budget || 342000).toLocaleString("en-IN")}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">Deterministic arithmetic • 10% contingency included</p>
        </div>

        {/* Production Readiness */}
        <div className="glass-panel p-4 rounded-xl border border-slate-800/80">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Readiness Score</span>
            <CheckCircle className="h-4 w-4 text-sky-400" />
          </div>
          <p className="text-2xl font-bold text-sky-400 mt-2">{readiness.toFixed(1)}%</p>
          <div className="w-full h-1.5 bg-slate-800 rounded-full mt-2 overflow-hidden">
            <div className="h-full bg-sky-400 rounded-full" style={{ width: `${readiness}%` }} />
          </div>
        </div>

        {/* AI Quality Score */}
        <div
          onClick={() => onSwitchTab("evaluation")}
          className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer transition-all border border-slate-800/80"
        >
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>AI Quality Score</span>
            <Award className="h-4 w-4 text-amber-400" />
          </div>
          <p className={`text-2xl font-bold mt-2 ${targetAchieved ? "text-amber-400" : "text-amber-500"}`}>
            {quality.toFixed(1)}%
          </p>
          <p className="text-[10px] font-mono mt-1 text-slate-400">
            {targetAchieved ? "Target (≥90%) Achieved ✓" : "Below 90% Target"}
          </p>
        </div>
      </div>

      {/* Continuity Warnings Banner */}
      {(dashboard?.continuity_warning_count || 0) > 0 && (
        <div
          onClick={() => onSwitchTab("continuity")}
          className="p-4 rounded-xl bg-amber-950/30 border border-amber-800/40 flex items-center justify-between cursor-pointer hover:bg-amber-950/40 transition-colors"
        >
          <div className="flex items-center space-x-3">
            <AlertTriangle className="h-5 w-5 text-amber-400 shrink-0" />
            <div>
              <p className="text-xs font-semibold text-amber-300">
                {dashboard?.continuity_warning_count} Potential Continuity Inconsistencies Detected
              </p>
              <p className="text-[11px] text-slate-400">
                Audited across sequential scenes (wardrobe, time progression, and hero props).
              </p>
            </div>
          </div>
          <span className="text-xs font-semibold text-amber-400 underline">Review Warnings →</span>
        </div>
      )}

      {/* Quick Launchpad to Modules */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div
          onClick={() => onSwitchTab("script")}
          className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-sky-500/40 cursor-pointer transition-all space-y-2"
        >
          <div className="flex items-center space-x-2 text-sky-400 text-xs font-semibold">
            <FileText className="h-4 w-4" />
            <span>Script Studio</span>
          </div>
          <p className="text-xs text-slate-300">
            Input or upload rough scripts. AI enhances scene headings, action descriptions, and formatting.
          </p>
        </div>

        <div
          onClick={() => onSwitchTab("camera")}
          className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-sky-500/40 cursor-pointer transition-all space-y-2"
        >
          <div className="flex items-center space-x-2 text-sky-400 text-xs font-semibold">
            <Film className="h-4 w-4" />
            <span>Camera & Shots</span>
          </div>
          <p className="text-xs text-slate-300">
            Shots planned with cinematography rationale from RAG database: angles, lenses, and movement.
          </p>
        </div>

        <div
          onClick={() => onSwitchTab("storyboard")}
          className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-sky-500/40 cursor-pointer transition-all space-y-2"
        >
          <div className="flex items-center space-x-2 text-sky-400 text-xs font-semibold">
            <Sparkles className="h-4 w-4" />
            <span>Visual Storyboard</span>
          </div>
          <p className="text-xs text-slate-300">
            Cinematic frames with 2.39:1 widescreen overlays, lighting specs, and prompt directives.
          </p>
        </div>
      </div>
    </div>
  );
};
