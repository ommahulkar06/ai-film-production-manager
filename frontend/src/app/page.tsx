"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clapperboard,
  DollarSign,
  Film,
  FolderKanban,
  Loader2,
  PackageCheck,
  PlusCircle,
  RefreshCw,
  Sparkles
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { api } from "@/lib/api";
import { GlobalDashboard } from "@/types";

function formatDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleString([], {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit"
  });
}

function statusClasses(status: string): string {
  if (status === "ready") return "bg-emerald-950/40 text-emerald-300 border-emerald-800/60";
  if (status === "processing") return "bg-sky-950/40 text-sky-300 border-sky-800/60";
  if (status === "failed") return "bg-rose-950/40 text-rose-300 border-rose-800/60";
  return "bg-slate-800/70 text-slate-300 border-slate-700";
}

export default function DashboardPage() {
  const [data, setData] = useState<GlobalDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getGlobalDashboard());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load the dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="min-h-screen bg-[#070a11] text-slate-100 flex flex-col">
      <Navbar isDemoMode={data?.demo_mode} />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar activeTab="dashboard" />

        <main className="flex-1 p-6 overflow-y-auto max-w-7xl mx-auto w-full space-y-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between p-6 rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900 to-sky-950/40 border border-slate-800">
            <div className="space-y-1">
              <div className="flex items-center space-x-2 text-sky-400 text-xs font-mono font-bold uppercase">
                <Film className="h-4 w-4" />
                <span>Portfolio Dashboard</span>
              </div>
              <h1 className="text-xl font-bold text-white">Production overview</h1>
              <p className="text-xs text-slate-400">
                Every figure below is read from saved projects, scenes, and budgets.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={load}
                disabled={loading}
                className="inline-flex items-center space-x-2 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 disabled:opacity-50"
              >
                {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
                <span>Refresh</span>
              </button>
              <Link
                href="/projects/new"
                className="inline-flex items-center space-x-2 rounded-lg bg-sky-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
              >
                <PlusCircle className="h-3.5 w-3.5" />
                <span>New Project</span>
              </Link>
            </div>
          </div>

          {error && (
            <div className="flex items-start space-x-2 rounded-xl border border-rose-900/60 bg-rose-950/30 p-4 text-xs text-rose-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div className="space-y-1">
                <p className="font-semibold">Dashboard could not be loaded</p>
                <p>{error}</p>
              </div>
            </div>
          )}

          {!data && loading ? (
            <div className="flex items-center space-x-2 py-24 justify-center text-xs text-slate-400">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Loading saved production data…</span>
            </div>
          ) : data ? (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                    <span>Projects</span>
                    <FolderKanban className="h-4 w-4 text-sky-400" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-white">{data.total_projects}</p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    {data.ready_projects} ready • {data.draft_projects} in progress
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                    <span>Breaking-down Scenes</span>
                    <Clapperboard className="h-4 w-4 text-indigo-400" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-white">{data.total_scenes}</p>
                  <p className="mt-1 text-[11px] text-slate-400">Persisted scene records</p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                    <span>Budget Across Recent Projects</span>
                    <DollarSign className="h-4 w-4 text-emerald-400" />
                  </div>
                  <p className="mt-2 text-2xl font-bold text-emerald-400">
                    {data.currency_symbol}
                    {data.total_budget.toLocaleString("en-IN")}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">Confirmed arithmetic totals</p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
                  <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                    <span>Configured Model</span>
                    <Sparkles className="h-4 w-4 text-amber-400" />
                  </div>
                  <p className="mt-2 truncate text-sm font-bold text-white" title={data.model_used}>
                    {data.model_used}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    {data.demo_mode ? "Demo provider active" : "Live provider configured"}
                  </p>
                </div>
              </div>

              <div className="grid gap-6 lg:grid-cols-3">
                <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/70">
                  <div className="flex items-center justify-between border-b border-slate-800 p-4">
                    <div>
                      <h2 className="text-sm font-bold text-white">Recent Projects</h2>
                      <p className="text-[11px] text-slate-400">Most recently updated projects first</p>
                    </div>
                    <Link href="/projects" className="text-xs font-semibold text-sky-400 hover:text-sky-300">
                      View all
                    </Link>
                  </div>

                  {data.recent_projects.length === 0 ? (
                    <div className="p-10 text-center text-xs text-slate-400">
                      No projects yet. Create one to begin.
                    </div>
                  ) : (
                    <div className="divide-y divide-slate-800/70">
                      {data.recent_projects.map((project) => (
                        <Link
                          key={project.id}
                          href={`/projects/${project.id}`}
                          className="flex items-center justify-between gap-3 p-4 hover:bg-slate-800/30 transition-colors"
                        >
                          <div className="min-w-0 space-y-1">
                            <div className="flex items-center gap-2">
                              <span className="truncate text-sm font-semibold text-white">
                                {project.title}
                              </span>
                              <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase ${statusClasses(project.status)}`}>
                                {project.status}
                              </span>
                            </div>
                            <p className="truncate text-[11px] text-slate-400">
                              {project.genre} • {project.scene_count} scenes • {project.currency_symbol}
                              {project.budget_total.toLocaleString("en-IN")} • updated {formatDate(project.updated_at)}
                            </p>
                          </div>
                          <ArrowRight className="h-4 w-4 shrink-0 text-slate-500" />
                        </Link>
                      ))}
                    </div>
                  )}
                </div>

                <div className="space-y-6">
                  <div className="rounded-xl border border-slate-800 bg-slate-900/70">
                    <div className="border-b border-slate-800 p-4">
                      <h2 className="text-sm font-bold text-white">Quick actions</h2>
                      <p className="text-[11px] text-slate-400">Open a workspace directly</p>
                    </div>
                    <div className="space-y-1 p-2">
                      <Link
                        href="/assistant"
                        className="flex items-center space-x-2 rounded-lg px-3 py-2 text-xs text-slate-300 hover:bg-slate-800/60 hover:text-white"
                      >
                        <Sparkles className="h-3.5 w-3.5 text-sky-400" />
                        <span>Ask FilmGPT Assistant</span>
                      </Link>
                      <Link
                        href="/projects"
                        className="flex items-center space-x-2 rounded-lg px-3 py-2 text-xs text-slate-300 hover:bg-slate-800/60 hover:text-white"
                      >
                        <Clapperboard className="h-3.5 w-3.5 text-indigo-400" />
                        <span>Choose a project to break down</span>
                      </Link>
                      <Link
                        href="/projects"
                        className="flex items-center space-x-2 rounded-lg px-3 py-2 text-xs text-slate-300 hover:bg-slate-800/60 hover:text-white"
                      >
                        <DollarSign className="h-3.5 w-3.5 text-emerald-400" />
                        <span>Estimate a project budget</span>
                      </Link>
                      <Link
                        href="/projects"
                        className="flex items-center space-x-2 rounded-lg px-3 py-2 text-xs text-slate-300 hover:bg-slate-800/60 hover:text-white"
                      >
                        <PackageCheck className="h-3.5 w-3.5 text-amber-400" />
                        <span>Build a Final Production Pack</span>
                      </Link>
                    </div>
                  </div>

                  <div className="rounded-xl border border-slate-800 bg-slate-900/70">
                    <div className="border-b border-slate-800 p-4">
                      <h2 className="flex items-center gap-2 text-sm font-bold text-white">
                        <Activity className="h-4 w-4 text-sky-400" />
                        Recent activity
                      </h2>
                      <p className="text-[11px] text-slate-400">Generation jobs from the database</p>
                    </div>
                    {data.recent_activities.length === 0 ? (
                      <div className="p-6 text-center text-[11px] text-slate-400">
                        No production jobs have run yet.
                      </div>
                    ) : (
                      <div className="divide-y divide-slate-800/70">
                        {data.recent_activities.map((activity) => (
                          <div key={activity.job_id} className="space-y-1 p-3 text-[11px]">
                            <div className="flex items-center justify-between gap-2">
                              <span className="truncate font-semibold text-slate-200">
                                {activity.project_title}
                              </span>
                              <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase ${statusClasses(activity.status)}`}>
                                {activity.status}
                              </span>
                            </div>
                            <p className="truncate text-slate-400">{activity.message}</p>
                            <p className="text-slate-500">{formatDate(activity.updated_at)}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {data.total_projects === 0 && (
                <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-slate-800 p-10 text-center">
                  <CheckCircle2 className="h-8 w-8 text-slate-600" />
                  <p className="text-sm font-semibold text-white">Start with your first project</p>
                  <p className="max-w-md text-xs text-slate-400">
                    Create a project, add a screenplay, then run Screen Breakdown, Budget Estimator,
                    and Final Production Pack.
                  </p>
                  <Link
                    href="/projects/new"
                    className="mt-1 inline-flex items-center space-x-2 rounded-lg bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
                  >
                    <PlusCircle className="h-4 w-4" />
                    <span>Create New Project</span>
                  </Link>
                </div>
              )}
            </>
          ) : null}
        </main>
      </div>
    </div>
  );
}
