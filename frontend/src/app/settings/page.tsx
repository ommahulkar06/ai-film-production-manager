"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Cpu,
  Database,
  Loader2,
  RefreshCw,
  Server,
  Sliders
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { api, getApiBase } from "@/lib/api";
import { HealthStatus } from "@/types";

function StatusRow({
  label,
  value,
  ok
}: {
  label: string;
  value: React.ReactNode;
  ok?: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-slate-800/60 py-2.5 last:border-0">
      <span className="text-xs text-slate-400">{label}</span>
      <span
        className={`flex items-center gap-1.5 text-xs font-semibold ${
          ok === undefined ? "text-slate-200" : ok ? "text-emerald-300" : "text-amber-300"
        }`}
      >
        {ok !== undefined &&
          (ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />)}
        {value}
      </span>
    </div>
  );
}

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setHealth(await api.getHealth());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach the backend health endpoint.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="flex min-h-screen flex-col bg-[#070a11] text-slate-100">
      <Navbar isDemoMode={health?.demo_mode} />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar activeTab="settings" />

        <main className="mx-auto w-full max-w-4xl flex-1 space-y-6 overflow-y-auto p-6">
          <div className="space-y-1 rounded-2xl border border-slate-800 bg-slate-900/80 p-6">
            <div className="flex items-center gap-2 text-xs font-mono font-bold uppercase text-sky-400">
              <Sliders className="h-4 w-4" />
              <span>System status</span>
            </div>
            <h1 className="text-xl font-bold text-white">Provider & API configuration</h1>
            <p className="text-xs text-slate-400">
              Read-only. Environment variables are configured on the server; API keys are never sent to the browser.
            </p>
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-xl border border-rose-900/60 bg-rose-950/30 p-3 text-xs text-rose-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div className="rounded-2xl border border-slate-800 bg-slate-900/90">
            <div className="flex items-center justify-between border-b border-slate-800 p-4">
              <div className="flex items-center gap-2">
                <Server className="h-4 w-4 text-sky-400" />
                <h2 className="text-sm font-bold text-white">Backend health</h2>
              </div>
              <button
                type="button"
                onClick={load}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-[11px] font-semibold text-slate-200 hover:bg-slate-700 disabled:opacity-50"
              >
                {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
                <span>Refresh</span>
              </button>
            </div>

            <div className="p-4">
              {loading && !health ? (
                <div className="flex items-center gap-2 py-6 text-xs text-slate-400">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Checking backend…</span>
                </div>
              ) : health ? (
                <>
                  <StatusRow
                    label="Health"
                    value={health.status}
                    ok={health.status === "healthy"}
                  />
                  <StatusRow label="Service" value={health.service} />
                  <StatusRow label="Version" value={health.version} />
                  <StatusRow
                    label="Provider"
                    value={health.llm_provider}
                    ok={!health.demo_mode}
                  />
                  <StatusRow label="Model" value={health.llm_model} />
                  <StatusRow
                    label="LLM key configured"
                    value={health.llm_configured ? "Yes" : "No"}
                    ok={health.llm_configured}
                  />
                  <StatusRow
                    label="Demo provider"
                    value={health.demo_mode ? "Active" : "Off"}
                    ok={!health.demo_mode}
                  />
                  <StatusRow
                    label="Assistant"
                    value={health.assistant_enabled ? "Enabled" : "Disabled"}
                    ok={health.assistant_enabled}
                  />
                </>
              ) : (
                <p className="py-6 text-xs text-slate-400">No health information available.</p>
              )}
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-white">
                <Database className="h-4 w-4 text-emerald-400" />
                <span>API endpoint</span>
              </div>
              <p className="break-all rounded-lg bg-slate-950 p-2 font-mono text-[11px] text-slate-300">
                {getApiBase()}
              </p>
              <p className="text-[11px] text-slate-400">
                Configured through <code>NEXT_PUBLIC_API_URL</code> at build time.
              </p>
            </div>

            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-white">
                <Cpu className="h-4 w-4 text-sky-400" />
                <span>Provider stack</span>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-400">
                Gemini through LangChain, structured Pydantic outputs for Screen Breakdown, deterministic
                INR budget arithmetic, and a three-step LangGraph workflow for the Final Production Pack.
              </p>
              <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-950 p-2 text-[11px] text-slate-300">
                <Bot className="h-3.5 w-3.5 text-indigo-400" />
                <span>Gemini keys stay server-side.</span>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
