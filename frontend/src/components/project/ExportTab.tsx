"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clapperboard,
  Download,
  FileJson,
  FileText,
  Loader2,
  PackageCheck,
  Play,
  RefreshCw,
  ShieldCheck
} from "lucide-react";
import { GenerationJob, PackReadiness } from "@/types";
import { api } from "@/lib/api";

interface ExportTabProps {
  projectId: string;
  readiness: PackReadiness | null;
  loading?: boolean;
  onSwitchTab: (tab: string) => void;
  onRefresh: () => Promise<void> | void;
}

const POLL_INTERVAL_MS = 1500;
const MAX_POLLS = 80;

export const ExportTab: React.FC<ExportTabProps> = ({
  projectId,
  readiness,
  loading = false,
  onSwitchTab,
  onRefresh
}) => {
  const [job, setJob] = useState<GenerationJob | null>(null);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const pollJob = async (jobId: string) => {
    for (let attempt = 0; attempt < MAX_POLLS; attempt += 1) {
      const current = await api.getJobStatus(jobId);
      if (!mountedRef.current) return;
      setJob(current);
      if (current.status === "completed" || current.status === "failed") {
        if (current.status === "completed") {
          setNotice("Final Production Pack completed. The project is now READY.");
        } else {
          setError(current.error_message || current.message || "Production pack failed.");
        }
        await onRefresh();
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, POLL_INTERVAL_MS));
    }
    if (mountedRef.current) {
      setError("Timed out while waiting for the production pack job. Refresh to check its status.");
    }
  };

  const handleRun = async () => {
    setStarting(true);
    setError(null);
    setNotice(null);
    try {
      const started = await api.triggerProductionPack(projectId);
      setJob(started);
      await pollJob(started.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the production pack.");
    } finally {
      if (mountedRef.current) setStarting(false);
    }
  };

  const handleRefresh = async () => {
    setError(null);
    try {
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not refresh readiness.");
    }
  };

  const busy = starting || job?.status === "processing" || job?.status === "queued";
  const ready = Boolean(readiness?.ready);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-white">
            <PackageCheck className="h-4 w-4 text-amber-400" />
            Final Production Pack
          </h1>
          <p className="text-xs text-slate-400">
            Built only from saved screenplay, breakdown, and budget data. READY is set only after every step passes.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleRefresh}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            onClick={handleRun}
            disabled={!ready || busy}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
            <span>{busy ? "Building pack…" : ready ? "Build Final Pack" : "Not ready"}</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-900/60 bg-rose-950/30 p-3 text-xs text-rose-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-start gap-2 rounded-xl border border-emerald-900/60 bg-emerald-950/20 p-3 text-xs text-emerald-200">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      <div
        className={`rounded-xl border p-5 ${
          ready
            ? "border-emerald-800/50 bg-emerald-950/20"
            : "border-amber-800/50 bg-amber-950/20"
        }`}
      >
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            {ready ? (
              <ShieldCheck className="h-6 w-6 shrink-0 text-emerald-400" />
            ) : (
              <AlertTriangle className="h-6 w-6 shrink-0 text-amber-400" />
            )}
            <div>
              <p className={`text-sm font-bold ${ready ? "text-emerald-300" : "text-amber-300"}`}>
                {ready ? "Production pack is READY" : "Production pack is not ready"}
              </p>
              <p className="text-[11px] text-slate-400">
                {ready
                  ? "All required artifacts are saved and reconciled."
                  : loading
                  ? "Checking the saved screenplay, scenes, and budget…"
                  : readiness
                  ? `Missing: ${readiness.missing.join(", ")}`
                  : "Readiness has not been loaded yet."}
              </p>
            </div>
          </div>

          {ready && (
            <div className="flex flex-wrap gap-2">
              <a
                href={api.getExportPdfUrl(projectId)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
              >
                <Download className="h-3.5 w-3.5" />
                <span>PDF</span>
              </a>
              <a
                href={api.getExportJsonUrl(projectId)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
              >
                <Download className="h-3.5 w-3.5" />
                <span>JSON</span>
              </a>
            </div>
          )}
        </div>

        {job && (
          <div className="mt-4 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] text-slate-300">
              <span>
                {job.message || "Working…"} (step {job.current_step}/{job.total_steps})
              </span>
              <span className="font-mono">{job.progress_percentage}%</span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className={`h-full rounded-full transition-all ${
                  job.status === "failed" ? "bg-rose-500" : "bg-emerald-400"
                }`}
                style={{ width: `${Math.min(100, job.progress_percentage)}%` }}
              />
            </div>
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70">
        <div className="border-b border-slate-800 p-4">
          <h2 className="text-sm font-bold text-white">Readiness checklist</h2>
          <p className="text-[11px] text-slate-400">
            Each step reads persisted records; nothing is fabricated for the pack.
          </p>
        </div>
        <div className="grid gap-3 p-4 md:grid-cols-2">
          {!readiness ? (
            loading ? (
              <>
                {[0, 1].map((index) => (
                  <div key={index} className="space-y-2 rounded-lg border border-slate-800 p-3">
                    <div className="h-3.5 w-40 animate-pulse rounded bg-slate-800" />
                    <div className="h-3 w-full animate-pulse rounded bg-slate-800/60" />
                  </div>
                ))}
              </>
            ) : (
              <p className="text-xs text-slate-400">Readiness has not been calculated.</p>
            )
          ) : (
            readiness.steps.map((step) => (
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
                      Open {step.action_tab === "budget" ? "Budget" : "Breakdown"}
                      <span aria-hidden="true">→</span>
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
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-sky-400">
            <FileText className="h-4 w-4" />
            <span>Screenplay</span>
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            The saved screenplay is included verbatim in the PDF and JSON dossier.
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-indigo-400">
            <Clapperboard className="h-4 w-4" />
            <span>Scene breakdown</span>
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            Persisted scenes, characters, props, and production requirements are exported.
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400">
            <FileJson className="h-4 w-4" />
            <span>Confirmed budget</span>
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            Line items and verified INR totals are included with the readiness checklist.
          </p>
        </div>
      </div>
    </div>
  );
};
