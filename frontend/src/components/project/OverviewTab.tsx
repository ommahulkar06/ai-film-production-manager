"use client";

import React from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clapperboard,
  DollarSign,
  Download,
  FileText,
  MapPin,
  PackageCheck,
  Sparkles,
  Users
} from "lucide-react";
import { Project, DashboardSummary, PackReadiness } from "@/types";
import { api } from "@/lib/api";

interface OverviewTabProps {
  project: Project;
  dashboard: DashboardSummary | null;
  readiness: PackReadiness | null;
  dashboardLoading?: boolean;
  readinessLoading?: boolean;
  onSwitchTab: (tab: string) => void;
}

function LoadingBar({ className = "h-7 w-12" }: { className?: string }) {
  return <span className={`inline-block animate-pulse rounded bg-slate-800 ${className}`} />;
}

function money(symbol: string, value: number): string {
  return `${symbol}${Math.round(value).toLocaleString("en-IN")}`;
}

export const OverviewTab: React.FC<OverviewTabProps> = ({
  project,
  dashboard,
  readiness,
  dashboardLoading = false,
  readinessLoading = false,
  onSwitchTab
}) => {
  const sceneCount = dashboard?.scene_count ?? 0;
  const characterCount = dashboard?.character_count ?? 0;
  const locationCount = dashboard?.location_count ?? 0;
  const budgetTotal = dashboard?.estimated_budget ?? 0;
  const symbol = dashboard?.currency_symbol ?? "₹";
  const readinessValue = dashboard?.production_readiness ?? project.production_readiness ?? 0;
  const steps = readiness?.steps ?? [];

  return (
    <div className="space-y-6">
      <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-r from-slate-900 via-slate-900/90 to-sky-950/40 p-6 shadow-xl sm:p-8">
        <div className="relative z-10 flex flex-col justify-between gap-6 md:flex-row md:items-center">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-sky-400">
                {project.production_type || "Project"}
              </span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-slate-300">
                {project.genre}
              </span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-slate-300">
                {project.status}
              </span>
            </div>
            <h1 className="text-2xl font-extrabold tracking-tight text-white sm:text-3xl">
              {project.title}
            </h1>
            <p className="max-w-2xl text-xs text-slate-400 sm:text-sm">
              Target duration: {project.target_duration} mins • Region: {project.country_region} •
              Audience: {project.target_audience}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => onSwitchTab("breakdown")}
              className="flex items-center space-x-2 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-500 px-4 py-2.5 text-xs font-bold text-slate-950 shadow-lg shadow-sky-500/25 transition-all hover:from-sky-400 hover:to-indigo-400"
            >
              <Clapperboard className="h-4 w-4" />
              <span>Screen Breakdown</span>
            </button>
            <button
              type="button"
              onClick={() => onSwitchTab("pack")}
              className="flex items-center space-x-2 rounded-xl border border-slate-700 bg-slate-800 px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-slate-700"
            >
              <PackageCheck className="h-4 w-4" />
              <span>Final Production Pack</span>
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/70 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Scenes</span>
            <Clapperboard className="h-4 w-4 text-sky-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">
            {dashboardLoading ? <LoadingBar /> : sceneCount}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/70 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Characters</span>
            <Users className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">
            {dashboardLoading ? <LoadingBar /> : characterCount}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/70 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Locations</span>
            <MapPin className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">
            {dashboardLoading ? <LoadingBar /> : locationCount}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/70 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Budget</span>
            <DollarSign className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-lg font-bold text-emerald-400">
            {dashboardLoading ? <LoadingBar className="h-6 w-20" /> : money(symbol, budgetTotal)}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/70 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Readiness</span>
            <CheckCircle2 className="h-4 w-4 text-sky-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-sky-400">
            {dashboardLoading ? <LoadingBar /> : `${readinessValue.toFixed(0)}%`}
          </p>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-sky-400"
              style={{ width: `${dashboardLoading ? 0 : Math.min(100, readinessValue)}%` }}
            />
          </div>
        </div>
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/70 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Pack</span>
            <PackageCheck className="h-4 w-4 text-amber-400" />
          </div>
          <p className={`mt-2 text-lg font-bold ${readiness?.ready ? "text-emerald-400" : "text-amber-400"}`}>
            {readinessLoading && !readiness ? (
              <LoadingBar className="h-6 w-20" />
            ) : readiness ? (
              readiness.ready ? "Ready" : "Incomplete"
            ) : (
              "Unknown"
            )}
          </p>
          {readiness && !readiness.ready && (
            <p className="mt-1 text-[10px] text-slate-400">{readiness.missing.length} step(s) missing</p>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70">
        <div className="flex flex-col gap-2 border-b border-slate-800 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-bold text-white">
              <FileText className="h-4 w-4 text-sky-400" />
              Final Production Pack readiness
            </h2>
            <p className="text-[11px] text-slate-400">
              The pack can only be marked READY after every required step passes.
            </p>
          </div>
          {readiness?.ready ? (
            <div className="flex flex-wrap gap-2">
              <a
                href={api.getExportPdfUrl(project.id)}
                className="inline-flex items-center space-x-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
              >
                <Download className="h-3.5 w-3.5" />
                <span>Download PDF</span>
              </a>
              <a
                href={api.getExportJsonUrl(project.id)}
                className="inline-flex items-center space-x-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
              >
                <Download className="h-3.5 w-3.5" />
                <span>Download JSON</span>
              </a>
            </div>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-amber-800/60 bg-amber-950/30 px-3 py-2 text-[11px] font-semibold text-amber-300">
              <AlertTriangle className="h-3.5 w-3.5" />
              Not ready yet
            </span>
          )}
        </div>

        <div className="grid gap-3 p-4 md:grid-cols-2">
          {readinessLoading && steps.length === 0 ? (
            <>
              {[0, 1].map((index) => (
                <div key={index} className="space-y-2 rounded-lg border border-slate-800 p-3">
                  <LoadingBar className="h-3.5 w-40" />
                  <LoadingBar className="h-3 w-full" />
                </div>
              ))}
            </>
          ) : steps.length === 0 ? (
            <p className="text-xs text-slate-400">Readiness has not been calculated.</p>
          ) : (
            steps.map((step) => (
              <div
                key={step.key}
                className={`flex items-start justify-between gap-3 rounded-lg border p-3 ${
                  step.complete
                    ? "border-emerald-900/50 bg-emerald-950/20"
                    : "border-amber-900/50 bg-amber-950/20"
                }`}
              >
                <div className="space-y-1">
                  <p className={`text-xs font-semibold ${step.complete ? "text-emerald-300" : "text-amber-300"}`}>
                    {step.label}
                  </p>
                  <p className="text-[11px] text-slate-400">{step.detail}</p>
                  {!step.complete && step.action_tab && (
                    <button
                      type="button"
                      onClick={() => onSwitchTab(step.action_tab as string)}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-sky-400 hover:text-sky-300"
                    >
                      Fix in {step.action_tab === "budget" ? "Budget" : "Breakdown"}
                      <ArrowRight className="h-3 w-3" />
                    </button>
                  )}
                </div>
                {step.complete ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                ) : (
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
                )}
              </div>
            ))
          )}
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <button
          type="button"
          onClick={() => onSwitchTab("breakdown")}
          className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-left transition-all hover:border-sky-500/40"
        >
          <div className="flex items-center space-x-2 text-xs font-semibold text-sky-400">
            <Clapperboard className="h-4 w-4" />
            <span>Screen Breakdown</span>
          </div>
          <p className="text-xs text-slate-300">
            Submit or upload a screenplay, then generate an editable, persisted scene breakdown.
          </p>
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-sky-400">
            Open <ArrowRight className="h-3 w-3" />
          </span>
        </button>

        <button
          type="button"
          onClick={() => onSwitchTab("budget")}
          className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-left transition-all hover:border-emerald-500/40"
        >
          <div className="flex items-center space-x-2 text-xs font-semibold text-emerald-400">
            <DollarSign className="h-4 w-4" />
            <span>Budget Estimator</span>
          </div>
          <p className="text-xs text-slate-300">
            Recalculate deterministic INR totals, add confirmed custom expenses, and review advisory AI suggestions.
          </p>
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-400">
            Open <ArrowRight className="h-3 w-3" />
          </span>
        </button>

        <button
          type="button"
          onClick={() => onSwitchTab("pack")}
          className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-left transition-all hover:border-amber-500/40"
        >
          <div className="flex items-center space-x-2 text-xs font-semibold text-amber-400">
            <Sparkles className="h-4 w-4" />
            <span>Final Production Pack</span>
          </div>
          <p className="text-xs text-slate-300">
            Validate saved screenplay, breakdown, and budget, then export the dossier as PDF and JSON.
          </p>
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-400">
            Open <ArrowRight className="h-3 w-3" />
          </span>
        </button>
      </div>
    </div>
  );
};
