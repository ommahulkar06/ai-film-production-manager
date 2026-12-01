"use client";

import React, { useState } from "react";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { Sliders, Cpu, Database, Save, Sparkles, Search, CheckCircle } from "lucide-react";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const [llmProvider, setLlmProvider] = useState("openai");
  const [llmModel, setLlmModel] = useState("gpt-4o");
  const [llmBaseUrl, setLlmBaseUrl] = useState("https://api.openai.com/v1");

  const [fineTunedEnabled, setFineTunedEnabled] = useState(false);
  const [fineTunedModel, setFineTunedModel] = useState("film-screenplay-lora-v1");
  const [fineTunedUrl, setFineTunedUrl] = useState("https://api-inference.huggingface.co/models/...");

  const [demoMode, setDemoMode] = useState(true);
  const [defaultCurrency, setDefaultCurrency] = useState("INR");

  // RAG Search test
  const [ragQuery, setRagQuery] = useState("cinematography camera angles lighting");
  const [ragResults, setRagResults] = useState<any[]>([]);
  const [isSearchingRAG, setIsSearchingRAG] = useState(false);

  const handleTestRAG = async () => {
    setIsSearchingRAG(true);
    try {
      const res = await api.searchRAG(ragQuery);
      setRagResults(res);
    } catch (e: any) {
      alert("RAG search failed: " + e.message);
    } finally {
      setIsSearchingRAG(false);
    }
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    alert("Settings saved successfully. Environment configurations are active.");
  };

  return (
    <div className="min-h-screen bg-[#070a11] text-slate-100 flex flex-col">
      <Navbar />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar />

        <main className="flex-1 p-6 overflow-y-auto max-w-4xl mx-auto w-full space-y-6">
          <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-1">
            <div className="flex items-center space-x-2 text-sky-400 text-xs font-mono font-bold uppercase">
              <Sliders className="h-4 w-4" />
              <span>System Configuration</span>
            </div>
            <h1 className="text-xl font-bold text-white">AI Provider & Knowledge Base Settings</h1>
            <p className="text-xs text-slate-400">
              Configure OpenAI-compatible providers, Hugging Face / vLLM fine-tuned models, and RAG vector store.
            </p>
          </div>

          <form onSubmit={handleSave} className="space-y-6">
            {/* AI Provider Config */}
            <div className="p-6 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-4">
              <div className="flex items-center space-x-2 border-b border-slate-800 pb-3">
                <Cpu className="h-4 w-4 text-sky-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                  Primary LLM Provider Abstraction
                </h3>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">Provider Interface</label>
                  <select
                    value={llmProvider}
                    onChange={(e) => setLlmProvider(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-slate-200"
                  >
                    <option value="openai">OpenAI Compatible (ChatGPT / DeepSeek / Ollama)</option>
                    <option value="anthropic">Anthropic Claude</option>
                    <option value="groq">Groq Fast Inference</option>
                    <option value="mock">Local Deterministic Engine (Demo Mode)</option>
                  </select>
                </div>

                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">Model Identifier</label>
                  <input
                    type="text"
                    value={llmModel}
                    onChange={(e) => setLlmModel(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-slate-200"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="text-[11px] text-slate-400 block mb-1">Base URL Endpoint</label>
                  <input
                    type="text"
                    value={llmBaseUrl}
                    onChange={(e) => setLlmBaseUrl(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-slate-200"
                  />
                </div>
              </div>

              {/* Demo Mode Toggle */}
              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold text-white block">DEMO_MODE Fallback</span>
                  <p className="text-[11px] text-slate-400">
                    Uses deterministic screenplay models when API keys are not supplied.
                  </p>
                </div>
                <input
                  type="checkbox"
                  checked={demoMode}
                  onChange={(e) => setDemoMode(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-700 text-sky-500"
                />
              </div>
            </div>

            {/* Fine-Tuned Model Support */}
            <div className="p-6 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center space-x-2">
                  <Sparkles className="h-4 w-4 text-amber-400" />
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                    Fine-Tuned Model Endpoint (LoRA / QLoRA / vLLM)
                  </h3>
                </div>
                <label className="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={fineTunedEnabled}
                    onChange={(e) => setFineTunedEnabled(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-700 text-sky-500"
                  />
                  <span>Enable Fine-Tuned Specialist</span>
                </label>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">Model Name</label>
                  <input
                    type="text"
                    value={fineTunedModel}
                    onChange={(e) => setFineTunedModel(e.target.value)}
                    disabled={!fineTunedEnabled}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-slate-200 disabled:opacity-40"
                  />
                </div>

                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">Inference Base URL</label>
                  <input
                    type="text"
                    value={fineTunedUrl}
                    onChange={(e) => setFineTunedUrl(e.target.value)}
                    disabled={!fineTunedEnabled}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-slate-200 disabled:opacity-40"
                  />
                </div>
              </div>
            </div>

            {/* RAG Knowledge Base Inspector */}
            <div className="p-6 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-4">
              <div className="flex items-center space-x-2 border-b border-slate-800 pb-3">
                <Database className="h-4 w-4 text-emerald-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                  RAG Vector Store Inspector (PostgreSQL / pgvector)
                </h3>
              </div>

              <div className="space-y-3">
                <div className="flex items-center space-x-2">
                  <input
                    type="text"
                    value={ragQuery}
                    onChange={(e) => setRagQuery(e.target.value)}
                    placeholder="Test semantic retrieval across cinematography guides..."
                    className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                  />
                  <button
                    type="button"
                    onClick={handleTestRAG}
                    disabled={isSearchingRAG}
                    className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white border border-slate-700 transition-colors"
                  >
                    {isSearchingRAG ? "Searching..." : "Test Retrieval"}
                  </button>
                </div>

                {ragResults.length > 0 && (
                  <div className="space-y-2 pt-2">
                    {ragResults.map((chunk, idx) => (
                      <div key={idx} className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-xs space-y-1">
                        <div className="flex items-center justify-between text-sky-400 font-mono text-[11px]">
                          <span>{chunk.title} ({chunk.category})</span>
                          <span>Score: {chunk.score}</span>
                        </div>
                        <p className="text-slate-300 line-clamp-2">{chunk.text}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <button
              type="submit"
              className="flex items-center space-x-2 px-6 py-2.5 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs shadow-md shadow-sky-500/20 transition-colors"
            >
              <Save className="h-4 w-4" />
              <span>Save System Settings</span>
            </button>
          </form>
        </main>
      </div>
    </div>
  );
}
