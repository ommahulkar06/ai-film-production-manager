"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowUp,
  Loader2,
  MessageSquare,
  PanelLeft,
  Pencil,
  Plus,
  RefreshCw,
  Square,
  Trash2,
  X
} from "lucide-react";

import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { ChatMessage } from "@/components/assistant/ChatMessage";
import { api } from "@/lib/api";
import {
  AssistantConversationSummary,
  AssistantMessage,
  GenerationJob,
  Project
} from "@/types";

const SUGGESTIONS = [
  "Break down my script into scenes, characters, and production requirements.",
  "Review the budget and suggest realistic cost savings.",
  "What is still missing before this project is ready for a final production pack?",
  "Assemble the Final Production Pack from my saved data."
];

function nowIso(): string {
  return new Date().toISOString();
}

function deriveTitle(text: string): string {
  const clean = text.replace(/\s+/g, " ").trim();
  return clean.length > 48 ? `${clean.slice(0, 48)}…` : clean || "New conversation";
}

type AssistantStreamEvent =
  | { type: "chunk"; text?: string }
  | { type: "error"; message?: string }
  | { type: "done"; message?: AssistantMessage; user_message?: AssistantMessage };

export default function AssistantPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<string>("");
  const [conversations, setConversations] = useState<AssistantConversationSummary[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeJob, setActiveJob] = useState<GenerationJob | null>(null);
  const [showHistory, setShowHistory] = useState(false);

  const abortRef = useRef<AbortController | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const messageSequence = useRef(0);

  const activeProject = useMemo(
    () => projects.find((project) => project.id === projectId) || null,
    [projects, projectId]
  );

  const scrollToBottom = (smooth = true) => {
    const node = scrollRef.current;
    if (!node) return;
    node.scrollTo({ top: node.scrollHeight, behavior: smooth ? "smooth" : "auto" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 180)}px`;
  }, [input]);

  useEffect(() => {
    let cancelled = false;

    async function init() {
      const [projectsResult, conversationsResult] = await Promise.allSettled([
        api.getProjects(),
        api.getConversations()
      ]);

      if (cancelled) return;

      const projectList = projectsResult.status === "fulfilled" ? projectsResult.value : [];
      const conversationList =
        conversationsResult.status === "fulfilled" ? conversationsResult.value : [];

      setProjects(projectList);
      setConversations(conversationList);

      const params =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search)
          : new URLSearchParams();
      const requestedConversation = params.get("conversation");
      const requestedProject = params.get("project");

      const initialConversation = requestedConversation
        ? conversationList.find((conversation) => conversation.id === requestedConversation)
        : conversationList[0];

      const initialProject =
        requestedProject ||
        initialConversation?.project_id ||
        projectList[0]?.id ||
        "";

      if (!cancelled) {
        setProjectId(initialProject);
        setLoadingHistory(false);
      }

      if (initialConversation) {
        try {
          const conversation = await api.getConversation(initialConversation.id);
          if (!cancelled) {
            setActiveConversationId(conversation.id);
            setMessages(conversation.messages);
            if (conversation.project_id) setProjectId(conversation.project_id);
          }
        } catch (err) {
          if (!cancelled) setError((err as Error).message);
        }
      }
    }

    init();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!activeJob?.job_id) return;
    if (activeJob.status === "completed" || activeJob.status === "failed") return;

    let cancelled = false;
    const timer = window.setInterval(async () => {
      try {
        const updated = await api.getJobStatus(activeJob.job_id);
        if (!cancelled) setActiveJob(updated);
      } catch {
        if (!cancelled) {
          setActiveJob((current) =>
            current ? { ...current, message: "Status polling failed. Check the project page." } : current
          );
        }
      }
    }, 2000);

    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [activeJob?.job_id, activeJob?.status]);

  const refreshConversations = async () => {
    try {
      const list = await api.getConversations();
      setConversations(list);
      return list;
    } catch {
      return null;
    }
  };

  const openConversation = async (conversationId: string) => {
    setError(null);
    setLoadingHistory(true);
    setShowHistory(false);
    try {
      const conversation = await api.getConversation(conversationId);
      setActiveConversationId(conversation.id);
      setMessages(conversation.messages);
      if (conversation.project_id) setProjectId(conversation.project_id);
      window.setTimeout(() => scrollToBottom(false), 0);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoadingHistory(false);
    }
  };

  const startNewConversation = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    setSending(false);
    setActiveConversationId(null);
    setMessages([]);
    setInput("");
    setError(null);
    setShowHistory(false);
  };

  const deleteConversation = async (conversationId: string) => {
    if (!window.confirm("Delete this conversation and all of its messages?")) return;
    try {
      await api.deleteConversation(conversationId);
      setConversations((prev) => prev.filter((conversation) => conversation.id !== conversationId));
      if (activeConversationId === conversationId) startNewConversation();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const renameConversation = async (conversationId: string, currentTitle: string) => {
    const nextTitle = window.prompt("Rename conversation", currentTitle)?.trim();
    if (!nextTitle || nextTitle === currentTitle) return;
    try {
      const updated = await api.renameConversation(conversationId, nextTitle);
      setConversations((prev) =>
        prev.map((conversation) =>
          conversation.id === conversationId
            ? { ...conversation, title: updated.title, updated_at: updated.updated_at }
            : conversation
        )
      );
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const ensureConversation = async (): Promise<{ id: string; created: boolean }> => {
    if (activeConversationId) return { id: activeConversationId, created: false };
    const conversation = await api.createConversation({
      project_id: projectId || null
    });
    setActiveConversationId(conversation.id);
    setConversations((prev) => [
      {
        id: conversation.id,
        project_id: conversation.project_id,
        title: conversation.title,
        created_at: conversation.created_at,
        updated_at: conversation.updated_at
      },
      ...prev
    ]);
    return { id: conversation.id, created: true };
  };

  const sendMessage = async (rawText?: string) => {
    const text = (rawText ?? input).trim();
    if (!text || sending) return;

    setError(null);
    setInput("");
    setSending(true);

    messageSequence.current += 1;
    const temporaryUserId = `temp-user-${messageSequence.current}`;
    const streamingId = `streaming-${messageSequence.current}`;

    try {
      const { id: conversationId, created } = await ensureConversation();

      const userMessage: AssistantMessage = {
        id: temporaryUserId,
        conversation_id: conversationId,
        role: "user",
        content: text,
        used_fallback: false,
        usage: {},
        metadata_info: {},
        status: "completed",
        created_at: nowIso()
      };

      const placeholder: AssistantMessage = {
        id: streamingId,
        conversation_id: conversationId,
        role: "assistant",
        content: "",
        used_fallback: false,
        usage: {},
        metadata_info: {},
        status: "streaming",
        created_at: nowIso()
      };

      setMessages((prev) => [...prev, userMessage, placeholder]);

      const controller = new AbortController();
      abortRef.current = controller;

      const response = await api.streamAssistantMessage(
        conversationId,
        text,
        projectId || null,
        controller.signal
      );

      const reader = response.body?.getReader();
      if (!reader) throw new Error("The assistant stream returned no body.");

      const decoder = new TextDecoder();
      let buffer = "";

      const handleEvent = (payload: AssistantStreamEvent) => {
        if (payload.type === "chunk" && typeof payload.text === "string") {
          setMessages((prev) =>
            prev.map((message) =>
              message.id === streamingId
                ? { ...message, content: message.content + payload.text }
                : message
            )
          );
          return;
        }

        if (payload.type === "error") {
          setError(
            `The model stream reported an error (${payload.message || "unknown"}). Partial output was preserved.`
          );
          return;
        }

        if (payload.type === "done") {
          setMessages((prev) =>
            prev.map((message) => {
              if (message.id === streamingId && payload.message) {
                return payload.message as AssistantMessage;
              }
              if (message.id === temporaryUserId && payload.user_message) {
                return payload.user_message as AssistantMessage;
              }
              return message;
            })
          );
        }
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        let boundary = buffer.indexOf("\n\n");
        while (boundary !== -1) {
          const rawEvent = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);
          const dataLine = rawEvent
            .split("\n")
            .find((line) => line.startsWith("data:"));
          if (dataLine) {
            try {
              handleEvent(JSON.parse(dataLine.slice(5).trim()));
            } catch {
              // Ignore malformed keepalive frames.
            }
          }
          boundary = buffer.indexOf("\n\n");
        }
      }

      if (created) {
        try {
          await api.renameConversation(conversationId, deriveTitle(text));
        } catch {
          // Title is cosmetic; the message is already persisted.
        }
      }
      await refreshConversations();
    } catch (err) {
      const isAbort = (err as Error)?.name === "AbortError";
      if (isAbort) {
        setMessages((prev) =>
          prev.map((message) =>
            message.id === streamingId && message.content
              ? { ...message, status: "completed", content: `${message.content}\n\n_[Generation stopped]_` }
              : message
          )
        );
      } else {
        setError((err as Error).message);
        setMessages((prev) =>
          prev.map((message) =>
            message.id === streamingId && message.status === "streaming"
              ? {
                  ...message,
                  status: "failed",
                  content:
                    message.content ||
                    "The assistant request failed. No answer was invented. Check the backend logs and model configuration."
                }
              : message
          )
        );
      }
    } finally {
      abortRef.current = null;
      setSending(false);
    }
  };

  const stopStreaming = () => {
    abortRef.current?.abort();
  };

  const regenerateLast = async () => {
    if (!activeConversationId || sending) return;
    setSending(true);
    setError(null);
    try {
      const response = await api.regenerateAssistantMessage(activeConversationId, projectId || null);
      setMessages((prev) => {
        const withoutLastAssistant = [...prev];
        for (let index = withoutLastAssistant.length - 1; index >= 0; index -= 1) {
          if (withoutLastAssistant[index].role === "assistant") {
            withoutLastAssistant.splice(index, 1);
            break;
          }
        }
        return [...withoutLastAssistant, response.assistant_message];
      });
      await refreshConversations();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSending(false);
    }
  };

  const confirmProduction = async (targetProjectId: string) => {
    setError(null);
    try {
      const response = await api.confirmProductionPack(targetProjectId);
      if (response.job) setActiveJob(response.job);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const lastAssistantId = useMemo(() => {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      if (messages[index].role === "assistant") return messages[index].id;
    }
    return null;
  }, [messages]);

  return (
    <div className="h-screen flex flex-col bg-[#070a11] text-slate-100 overflow-hidden">
      <Navbar currentProjectTitle={activeProject?.title} />

      <div className="flex-1 min-h-0 flex overflow-hidden">
        <Sidebar />

        {/* Conversation history */}
        <aside
          className={`${showHistory ? "flex" : "hidden"} md:flex w-64 shrink-0 flex-col border-r border-slate-800/80 bg-[#080c15]`}
        >
          <div className="p-3 border-b border-slate-800/80">
            <button
              type="button"
              onClick={startNewConversation}
              className="w-full inline-flex items-center justify-center space-x-2 rounded-lg bg-sky-500 hover:bg-sky-400 px-3 py-2 text-xs font-semibold text-slate-950 transition-colors shadow-md shadow-sky-500/20"
            >
              <Plus className="h-4 w-4" />
              <span>New conversation</span>
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {conversations.length === 0 && (
              <p className="px-2 py-3 text-[11px] text-slate-500">No saved conversations yet.</p>
            )}
            {conversations.map((conversation) => {
              const isActive = conversation.id === activeConversationId;
              return (
                <div
                  key={conversation.id}
                  className={`group flex items-start space-x-2 rounded-lg px-2 py-2 text-xs transition-colors ${
                    isActive
                      ? "bg-sky-500/10 border border-sky-500/25 text-sky-200"
                      : "border border-transparent text-slate-400 hover:bg-slate-800/50 hover:text-slate-200"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => openConversation(conversation.id)}
                    className="min-w-0 flex-1 text-left"
                    title={conversation.title}
                  >
                    <span className="flex items-center space-x-1.5">
                      <MessageSquare className="h-3 w-3 shrink-0" />
                      <span className="truncate font-medium">{conversation.title}</span>
                    </span>
                    <span className="mt-0.5 block text-[10px] text-slate-600">
                      {new Date(conversation.updated_at).toLocaleDateString()}
                    </span>
                  </button>
                  <button
                    type="button"
                    onClick={() => renameConversation(conversation.id, conversation.title)}
                    className="mt-0.5 rounded p-1 text-slate-600 opacity-0 transition-opacity hover:bg-slate-800 hover:text-sky-300 group-hover:opacity-100"
                    title="Rename conversation"
                  >
                    <Pencil className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    onClick={() => deleteConversation(conversation.id)}
                    className="mt-0.5 rounded p-1 text-slate-600 opacity-0 transition-opacity hover:bg-rose-950/60 hover:text-rose-300 group-hover:opacity-100"
                    title="Delete conversation"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              );
            })}
          </div>

          <div className="border-t border-slate-800/80 p-3 space-y-2">
            <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 font-mono">
              Project context
            </label>
            <select
              value={projectId}
              onChange={(event) => setProjectId(event.target.value)}
              className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2 py-1.5 text-xs text-slate-200 outline-none focus:border-sky-500"
            >
              <option value="">No project (general advice)</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.title}
                </option>
              ))}
            </select>
            {projects.length === 0 && (
              <Link href="/projects/new" className="block text-[10.5px] text-sky-400 hover:text-sky-300">
                Create a project to ground answers in real data →
              </Link>
            )}
          </div>
        </aside>

        {/* Chat area */}
        <main className="flex-1 min-w-0 flex flex-col">
          <div className="shrink-0 border-b border-slate-800/80 px-4 md:px-6 py-3 flex items-center justify-between gap-3">
            <div className="flex items-center space-x-3 min-w-0">
              <button
                type="button"
                onClick={() => setShowHistory((current) => !current)}
                className="md:hidden rounded-lg border border-slate-800 p-1.5 text-slate-400 hover:text-slate-200"
                title="Toggle conversation history"
              >
                <PanelLeft className="h-4 w-4" />
              </button>
              <div className="min-w-0">
                <h1 className="text-sm font-semibold text-white truncate">FilmGPT Assistant</h1>
                <p className="text-[11px] text-slate-500 truncate">
                  Grounded in {activeProject ? activeProject.title : "general film-production knowledge"}
                </p>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              <Link
                href={activeProject ? `/projects/${activeProject.id}` : "/projects"}
                className="hidden sm:inline-flex items-center rounded-lg border border-slate-800 px-2.5 py-1.5 text-[11px] text-slate-400 transition-colors hover:border-slate-700 hover:text-slate-200"
              >
                Open project
              </Link>
              <button
                type="button"
                onClick={startNewConversation}
                className="inline-flex items-center space-x-1.5 rounded-lg border border-slate-800 px-2.5 py-1.5 text-[11px] text-slate-400 transition-colors hover:border-slate-700 hover:text-slate-200"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Reset chat</span>
              </button>
            </div>
          </div>

          {error && (
            <div className="shrink-0 mx-4 md:mx-6 mt-3 flex items-start justify-between gap-3 rounded-lg border border-rose-900/60 bg-rose-950/30 px-3 py-2 text-[11.5px] text-rose-200">
              <span className="flex items-start space-x-2">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <span>{error}</span>
              </span>
              <button type="button" onClick={() => setError(null)} className="text-rose-400 hover:text-rose-200">
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          )}

          {activeJob && (
            <div className="shrink-0 mx-4 md:mx-6 mt-3 rounded-lg border border-sky-900/60 bg-sky-950/20 px-3 py-2 text-[11.5px] text-sky-200">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold">
                  Production pack: {activeJob.status} · {activeJob.progress_percentage}% · step{" "}
                  {activeJob.current_step}/{activeJob.total_steps}
                </span>
                {activeProject && (
                  <Link
                    href={`/projects/${activeProject.id}`}
                    className="text-sky-400 hover:text-sky-300 font-medium"
                  >
                    View project →
                  </Link>
                )}
              </div>
              <p className="mt-1 text-[11px] text-sky-300/80">{activeJob.error_message || activeJob.message}</p>
            </div>
          )}

          <div ref={scrollRef} className="flex-1 min-h-0 overflow-y-auto px-4 md:px-6 py-5">
            <div className="mx-auto w-full max-w-3xl space-y-5">
              {loadingHistory ? (
                <div className="flex items-center space-x-2 text-xs text-slate-500">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Loading conversation…</span>
                </div>
              ) : messages.length === 0 ? (
                <div className="pt-8 md:pt-16 text-center space-y-5">
                  <div className="mx-auto h-12 w-12 rounded-2xl bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/25">
                    <MessageSquare className="h-6 w-6 text-white" />
                  </div>
                  <div className="space-y-1.5">
                    <h2 className="text-lg font-semibold text-white">How can FilmGPT help?</h2>
                    <p className="mx-auto max-w-md text-xs leading-relaxed text-slate-400">
                      Ask about story structure, scene requirements, budgets, or final pack readiness.
                      Answers use the selected project as live context.
                    </p>
                  </div>
                  <div className="mx-auto grid max-w-xl gap-2 sm:grid-cols-2">
                    {SUGGESTIONS.map((suggestion) => (
                      <button
                        key={suggestion}
                        type="button"
                        onClick={() => sendMessage(suggestion)}
                        className="rounded-xl border border-slate-800 bg-slate-900/50 px-3 py-2.5 text-left text-[11.5px] leading-snug text-slate-300 transition-colors hover:border-sky-800/70 hover:bg-slate-900 hover:text-slate-100"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((message) => (
                  <ChatMessage
                    key={message.id}
                    message={message}
                    isLastAssistant={message.id === lastAssistantId}
                    busy={sending}
                    onRegenerate={regenerateLast}
                    onConfirmProduction={confirmProduction}
                  />
                ))
              )}
            </div>
          </div>

          <div className="shrink-0 border-t border-slate-800/80 bg-[#070a11]/95 px-4 md:px-6 py-3">
            <div className="mx-auto w-full max-w-3xl">
              <div className="flex items-end space-x-2 rounded-2xl border border-slate-800 bg-slate-900/70 p-2 focus-within:border-sky-700/80">
                <textarea
                  ref={textareaRef}
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                      event.preventDefault();
                      sendMessage();
                    }
                  }}
                  rows={1}
                  placeholder="Ask FilmGPT about the screenplay, budget, or pack readiness…"
                  className="max-h-[180px] min-h-[38px] flex-1 resize-none bg-transparent px-2 py-2 text-[13px] text-slate-100 placeholder:text-slate-500 outline-none"
                  disabled={sending}
                />
                {sending ? (
                  <button
                    type="button"
                    onClick={stopStreaming}
                    className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-700 bg-slate-800 text-slate-200 transition-colors hover:bg-slate-700"
                    title="Stop generating"
                  >
                    <Square className="h-3.5 w-3.5" />
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => sendMessage()}
                    disabled={!input.trim()}
                    className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-500 text-slate-950 transition-colors hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-40"
                    title="Send message"
                  >
                    <ArrowUp className="h-4 w-4" />
                  </button>
                )}
              </div>
              <p className="mt-1.5 text-center text-[10px] text-slate-600">
                FilmGPT is read-only. Costly production jobs always require explicit confirmation. Enter to
                send, Shift+Enter for a new line.
              </p>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
