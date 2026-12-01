"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle, RefreshCw, Shirt, Clock, Package } from "lucide-react";
import { ContinuityIssue } from "@/types";
import { api } from "@/lib/api";

interface ContinuityTabProps {
  projectId: string;
  issues: ContinuityIssue[];
  onIssuesUpdated: (updated: ContinuityIssue[]) => void;
}

export const ContinuityTab: React.FC<ContinuityTabProps> = ({
  projectId,
  issues,
  onIssuesUpdated,
}) => {
  const [isAuditing, setIsAuditing] = useState(false);

  const handleAudit = async () => {
    setIsAuditing(true);
    try {
      const refreshed = await api.auditContinuity(projectId);
      onIssuesUpdated(refreshed);
    } catch (e: any) {
      alert("Continuity audit failed: " + e.message);
    } finally {
      setIsAuditing(false);
    }
  };

  const handleResolve = async (issueId: string) => {
    try {
      const resolved = await api.resolveContinuity(projectId, issueId);
      onIssuesUpdated(issues.map((i) => (i.id === issueId ? resolved : i)));
    } catch (e: any) {
      alert("Error resolving issue: " + e.message);
    }
  };

  const unresolved = issues.filter((i) => !i.resolved);
  const resolved = issues.filter((i) => i.resolved);

  return (
    <div className="space-y-6">
      {/* Header Toolbar */}
      <div className="flex items-center justify-between p-4 rounded-xl bg-slate-900/60 border border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
            Script Continuity Audit ({unresolved.length} Unresolved Issues)
          </h3>
          <p className="text-xs text-slate-400">
            Algorithmic cross-scene validation of wardrobe, day/night transitions, and hero props
          </p>
        </div>

        <button
          onClick={handleAudit}
          disabled={isAuditing}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${isAuditing ? "animate-spin" : ""}`} />
          <span>Re-Audit Continuity</span>
        </button>
      </div>

      {/* Issues List */}
      <div className="space-y-4">
        {issues.length === 0 ? (
          <div className="p-12 text-center text-slate-400 border border-dashed border-slate-800 rounded-xl space-y-2">
            <CheckCircle className="h-8 w-8 mx-auto text-emerald-400" />
            <p className="text-sm font-semibold text-slate-200">Zero Continuity Conflicts Found</p>
            <p className="text-xs">All character wardrobe, time-of-day progression, and props match seamlessly across scenes.</p>
          </div>
        ) : (
          issues.map((issue) => {
            const isHigh = issue.severity === "high";
            const isWarning = issue.severity === "warning";

            return (
              <div
                key={issue.id}
                className={`p-5 rounded-xl border transition-all space-y-3 ${
                  issue.resolved
                    ? "bg-slate-950/40 border-slate-800 opacity-60"
                    : isHigh
                    ? "bg-red-950/20 border-red-800/50"
                    : isWarning
                    ? "bg-amber-950/20 border-amber-800/50"
                    : "bg-slate-900/80 border-slate-800"
                }`}
              >
                <div className="flex items-center justify-between border-b border-slate-800/80 pb-2.5">
                  <div className="flex items-center space-x-2.5">
                    <span
                      className={`text-[11px] font-bold px-2 py-0.5 rounded border uppercase font-mono ${
                        isHigh
                          ? "bg-red-950/40 text-red-400 border-red-800"
                          : isWarning
                          ? "bg-amber-950/40 text-amber-400 border-amber-800"
                          : "bg-sky-950/40 text-sky-400 border-sky-800"
                      }`}
                    >
                      {issue.category} • {issue.severity}
                    </span>

                    <span className="text-xs text-slate-400 font-mono">
                      Affecting {issue.scene_from_id} → {issue.scene_to_id}
                    </span>
                  </div>

                  {!issue.resolved ? (
                    <button
                      onClick={() => handleResolve(issue.id)}
                      className="px-3 py-1 rounded bg-slate-800 hover:bg-emerald-600 hover:text-white text-slate-300 text-xs font-semibold border border-slate-700 transition-colors"
                    >
                      Mark as Resolved
                    </button>
                  ) : (
                    <span className="text-xs text-emerald-400 font-semibold flex items-center space-x-1">
                      <CheckCircle className="h-3.5 w-3.5" />
                      <span>Resolved by Supervisor</span>
                    </span>
                  )}
                </div>

                <p className="text-xs text-slate-200 leading-relaxed font-medium">
                  {issue.issue_text}
                </p>

                {issue.suggestion && (
                  <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800/60 text-xs text-slate-400">
                    <strong className="text-sky-300 font-semibold">Recommended Fix:</strong> {issue.suggestion}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
