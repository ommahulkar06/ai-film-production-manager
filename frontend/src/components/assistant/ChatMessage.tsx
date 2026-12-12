"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  Check,
  Copy,
  Loader2,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  User
} from "lucide-react";

import { AssistantMessage } from "@/types";
import { MessageContent } from "@/components/assistant/MessageContent";

interface ChatMessageProps {
  message: AssistantMessage;
  isLastAssistant: boolean;
  busy: boolean;
  onRegenerate: () => void;
  onConfirmProduction: (projectId: string) => Promise<void> | void;
}

function formatTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export const ChatMessage: React.FC<ChatMessageProps> = ({
  message,
  isLastAssistant,
  busy,
  onRegenerate,
  onConfirmProduction
}) => {
  const [copied, setCopied] = useState(false);
  const [acknowledged, setAcknowledged] = useState(false);
  const [confirming, setConfirming] = useState(false);

  const metadata = message.metadata_info as {
    requires_confirmation?: boolean;
    action?: string;
    project_id?: string;
    error_category?: string;
    error_detail?: string;
    fallback_reason?: string;
  };

  const isUser = message.role === "user";
  const isStreaming = message.status === "streaming";
  const requiresConfirmation =
    metadata.requires_confirmation === true && metadata.action === "production_pack";

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  const handleConfirm = async () => {
    const projectId = metadata.project_id;
    if (!projectId) return;
    setConfirming(true);
    try {
      await onConfirmProduction(projectId);
    } finally {
      setConfirming(false);
    }
  };

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] md:max-w-[75%] space-y-1">
          <div className="flex items-center justify-end space-x-2 text-[10px] uppercase tracking-wider text-slate-500 font-mono">
            <span>You</span>
            <User className="h-3 w-3" />
          </div>
          <div className="rounded-2xl rounded-tr-sm bg-sky-500/15 border border-sky-500/25 px-4 py-3 text-[13.5px] leading-relaxed text-slate-100 whitespace-pre-wrap">
            {message.content}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start space-x-3">
      <div className="h-8 w-8 shrink-0 rounded-lg bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/20">
        <Sparkles className="h-4 w-4 text-white" />
      </div>

      <div className="min-w-0 flex-1 space-y-1.5">
        <div className="flex flex-wrap items-center gap-2 text-[10px] uppercase tracking-wider text-slate-500 font-mono">
          <span className="text-sky-300">FilmGPT</span>
          {message.model_used && <span className="normal-case tracking-normal text-slate-500">{message.model_used}</span>}
          {message.used_fallback && (
            <span className="rounded border border-amber-800/60 bg-amber-950/40 px-1.5 py-0.5 text-[9px] text-amber-400">
              {message.provider === "demo" ? "Demo model" : "Fallback model"}
            </span>
          )}
          {message.status === "failed" && (
            <span className="rounded border border-rose-800/60 bg-rose-950/40 px-1.5 py-0.5 text-[9px] text-rose-300">
              Failed
            </span>
          )}
          <span className="normal-case tracking-normal text-slate-600">{formatTime(message.created_at)}</span>
        </div>

        <div className="rounded-2xl rounded-tl-sm border border-slate-800/80 bg-slate-900/60 px-4 py-3">
          {isStreaming && !message.content ? (
            <div className="flex items-center space-x-2 text-xs text-slate-400">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              <span>Thinking through the production plan…</span>
            </div>
          ) : (
            <MessageContent content={message.content} />
          )}

          {isStreaming && message.content && (
            <span className="mt-1 inline-block h-3.5 w-1.5 animate-pulse rounded-sm bg-sky-400 align-middle" />
          )}

          {metadata.error_category && (
            <div className="mt-3 flex items-start space-x-2 rounded-lg border border-rose-900/60 bg-rose-950/30 px-3 py-2 text-[11px] text-rose-300">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <div className="space-y-1">
                <p className="font-semibold">Provider error: {metadata.error_category}</p>
                {metadata.error_detail && (
                  <p className="break-words text-rose-200/80">{metadata.error_detail}</p>
                )}
                <p className="text-rose-200/70">No answer was invented.</p>
              </div>
            </div>
          )}
        </div>

        {requiresConfirmation && (
          <div className="rounded-xl border border-amber-800/60 bg-amber-950/20 p-3 space-y-2">
            <div className="flex items-center space-x-2 text-xs font-semibold text-amber-300">
              <ShieldAlert className="h-4 w-4" />
              <span>Costly action requires confirmation</span>
            </div>
            <p className="text-[11.5px] leading-relaxed text-amber-100/80">
              The Final Production Pack validates and assembles your saved screenplay, breakdown,
              and budget through a three-step LangGraph workflow. Confirm below to enqueue the job.
            </p>
            <label className="flex items-start space-x-2 text-[11.5px] text-amber-100/90">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(event) => setAcknowledged(event.target.checked)}
                className="mt-0.5 h-3.5 w-3.5 rounded border-amber-700 bg-slate-900 accent-amber-500"
              />
              <span>I understand this will enqueue the production pack job.</span>
            </label>
            <button
              type="button"
              disabled={!acknowledged || confirming}
              onClick={handleConfirm}
              className="inline-flex items-center space-x-1.5 rounded-lg bg-amber-500 px-3 py-1.5 text-[11px] font-semibold text-slate-950 transition-colors hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {confirming ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
              <span>{confirming ? "Starting production pack…" : "Run production pack"}</span>
            </button>
          </div>
        )}

        <div className="flex items-center space-x-1 pt-0.5">
          <button
            type="button"
            onClick={handleCopy}
            disabled={!message.content}
            className="inline-flex items-center space-x-1 rounded-md px-2 py-1 text-[10.5px] text-slate-500 transition-colors hover:bg-slate-800/70 hover:text-slate-200 disabled:opacity-40"
            title="Copy answer"
          >
            {copied ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
            <span>{copied ? "Copied" : "Copy"}</span>
          </button>

          {isLastAssistant && !isStreaming && (
            <button
              type="button"
              onClick={onRegenerate}
              disabled={busy}
              className="inline-flex items-center space-x-1 rounded-md px-2 py-1 text-[10.5px] text-slate-500 transition-colors hover:bg-slate-800/70 hover:text-slate-200 disabled:opacity-40"
              title="Regenerate answer"
            >
              <RotateCcw className="h-3 w-3" />
              <span>Regenerate</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
