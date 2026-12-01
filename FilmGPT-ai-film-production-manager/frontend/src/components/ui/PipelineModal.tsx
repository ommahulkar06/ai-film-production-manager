"use client";

import React, { useEffect, useRef, useState } from "react";
import { CheckCircle2, Loader2, Sparkles, AlertCircle, X } from "lucide-react";
import { api } from "@/lib/api";
import { GenerationJob } from "@/types";

interface PipelineModalProps {
  isOpen: boolean;
  onClose: () => void;
  projectId: string;
  onCompleted: () => void;
}

const PIPELINE_STEPS = [
  { step: 1, label: "Analyzing Script & Preprocessing" },
  { step: 2, label: "Enhancing Screenplay to Industry Master Format" },
  { step: 3, label: "Breaking Into Scenes, Characters & Locations" },
  { step: 4, label: "Planning Shots & RAG Cinematography Rationale" },
  { step: 5, label: "Preparing Production Requirements & Schedule" },
  { step: 6, label: "Estimating Deterministic Production Budget" },
  { step: 7, label: "Generating Multilingual Screenplays (Hindi & Marathi)" },
  { step: 8, label: "Synthesizing Storyboard Keyframes" },
  { step: 9, label: "Auditing Scene Continuity & Optimizations" },
  { step: 10, label: "Finalizing Production Pack & Benchmark Eval" },
];

const POLL_INTERVAL_MS = 1000;
const MAX_CONSECUTIVE_POLL_FAILURES = 3;

export const PipelineModal: React.FC<PipelineModalProps> = ({
  isOpen,
  onClose,
  projectId,
  onCompleted,
}) => {
  const [job, setJob] = useState<GenerationJob | null>(null);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!isOpen) return;

    let cancelled = false;
    let pollFailures = 0;

    const stopPolling = () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };

    async function startPipeline() {
      setIsProcessing(true);
      setErrorMsg(null);
      setJob(null);
      pollFailures = 0;

      let initialJob: GenerationJob;
      try {
        initialJob = await api.triggerProductionPack(projectId);
      } catch (err) {
        if (cancelled) return;
        setIsProcessing(false);
        setErrorMsg(
          `Could not start the production pipeline: ${
            err instanceof Error ? err.message : "Unknown error"
          }`
        );
        return;
      }

      if (cancelled) {
        stopPolling();
        return;
      }

      setJob(initialJob);

      stopPolling();
      pollRef.current = setInterval(async () => {
        try {
          const status = await api.getJobStatus(initialJob.job_id);
          if (cancelled) return;

          pollFailures = 0;
          setJob(status);

          if (status.status === "completed") {
            stopPolling();
            setIsProcessing(false);
            window.setTimeout(() => {
              if (!cancelled) onCompleted();
            }, 1200);
          } else if (status.status === "failed") {
            stopPolling();
            setIsProcessing(false);
            setErrorMsg(
              status.error_message || "The production pipeline reported a failure."
            );
          }
        } catch (err) {
          if (cancelled) return;
          pollFailures += 1;

          if (pollFailures >= MAX_CONSECUTIVE_POLL_FAILURES) {
            stopPolling();
            setIsProcessing(false);
            setErrorMsg(
              `Lost contact with the backend while polling job ${initialJob.job_id}. ` +
                `Progress is unknown — open the project to check the real job status. ` +
                `(${err instanceof Error ? err.message : "network error"})`
            );
            return;
          }

          setJob((current) =>
            current
              ? {
                  ...current,
                  message: `Status check failed, retrying (${pollFailures}/${MAX_CONSECUTIVE_POLL_FAILURES})…`,
                }
              : current
          );
        }
      }, POLL_INTERVAL_MS);
    }

    startPipeline();

    return () => {
      cancelled = true;
      stopPolling();
    };
  }, [isOpen, projectId, onCompleted]);

  if (!isOpen) return null;

  const currentStep = job?.current_step ?? 0;
  const progressPercent = Math.max(
    0,
    Math.min(100, job?.progress_percentage ?? currentStep * 10)
  );
  const isCompleted = job?.status === "completed";
  const isFailed = job?.status === "failed" || !!errorMsg;

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="relative w-full max-w-xl bg-[#0b0f19] border border-slate-800 rounded-2xl shadow-2xl overflow-hidden p-6 text-slate-100">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-800/80">
          <div className="flex items-center space-x-3">
            <div className="p-2 rounded-lg bg-sky-500/10 text-sky-400 border border-sky-500/20">
              <Sparkles className="h-5 w-5 animate-pulse" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">
                Generating Complete Production Package
              </h3>
              <p className="text-xs text-slate-400">
                Executing 10-step AI film pre-production pipeline
              </p>
            </div>
          </div>
          {!isProcessing && (
            <button
              onClick={onClose}
              className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Progress Bar */}
        <div className="my-5">
          <div className="flex justify-between text-xs font-mono text-slate-400 mb-1.5">
            <span>Overall Progress</span>
            <span className="text-sky-400 font-bold">{progressPercent}%</span>
          </div>
          <div className="w-full h-2.5 bg-slate-900 rounded-full overflow-hidden border border-slate-800">
            <div
              className="h-full bg-gradient-to-r from-sky-500 via-indigo-500 to-cyan-400 transition-all duration-500 ease-out"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          {job?.message && !errorMsg && (
            <p className="mt-2 text-[11px] text-slate-400">{job.message}</p>
          )}
        </div>

        {/* Error Notification */}
        {errorMsg && (
          <div className="mb-4 p-3 bg-red-950/40 border border-red-800/50 rounded-lg text-red-400 text-xs flex items-start space-x-2">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Step List */}
        <div className="space-y-2 max-h-[340px] overflow-y-auto pr-1">
          {PIPELINE_STEPS.map((s) => {
            const isDone = isCompleted || currentStep > s.step;
            const isCurrent =
              isProcessing && currentStep === s.step && !isCompleted && !isFailed;

            return (
              <div
                key={s.step}
                className={`flex items-center justify-between p-2.5 rounded-lg text-xs transition-all ${
                  isCurrent
                    ? "bg-sky-950/40 border border-sky-500/40 text-white font-medium"
                    : isDone
                    ? "bg-slate-900/40 border border-slate-800/40 text-slate-300"
                    : "text-slate-400 bg-transparent"
                }`}
              >
                <div className="flex items-center space-x-3">
                  <span className="font-mono text-[11px] text-slate-400">Step {s.step}</span>
                  <span>{s.label}</span>
                </div>
                <div>
                  {isDone ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  ) : isCurrent ? (
                    <Loader2 className="h-4 w-4 text-sky-400 animate-spin" />
                  ) : (
                    <div className="h-3 w-3 rounded-full border border-slate-700" />
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="mt-5 pt-4 border-t border-slate-800/80 flex items-center justify-between gap-3 text-xs text-slate-400">
          <span>
            {isProcessing
              ? "Processing automatically..."
              : isCompleted
              ? "Production pack is ready."
              : isFailed
              ? "Pipeline did not complete."
              : "Waiting to start..."}
          </span>
          <button
            onClick={onClose}
            disabled={isProcessing}
            className="bg-sky-500 hover:bg-sky-400 disabled:opacity-40 disabled:cursor-not-allowed text-slate-950 font-semibold px-4 py-1.5 rounded-lg transition-colors"
          >
            {isProcessing ? "Running…" : isCompleted ? "View Production Pack" : "Close"}
          </button>
        </div>
      </div>
    </div>
  );
};
