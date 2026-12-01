"use client";

import React, { useState } from "react";
import {
  FileText,
  Upload,
  Mic,
  Sparkles,
  Layers,
  ArrowRight,
  Check,
  RefreshCw,
  FileCheck
} from "lucide-react";
import { Script } from "@/types";
import { api } from "@/lib/api";

interface ScriptTabProps {
  projectId: string;
  script: Script | null;
  onScriptUpdated: (script: Script) => void;
  onOpenPipeline: () => void;
}

export const ScriptTab: React.FC<ScriptTabProps> = ({
  projectId,
  script,
  onScriptUpdated,
  onOpenPipeline,
}) => {
  const [content, setContent] = useState<string>(script?.raw_content || "");
  const [isEnhancing, setIsEnhancing] = useState<boolean>(false);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [instructions, setInstructions] = useState<string>(
    "Format in industry-standard master-scene format with vivid sensory actions, sharp dialogue subtext, and clear scene headers."
  );

  const handleSaveText = async () => {
    try {
      const updated = await api.submitScriptText(projectId, content, "text");
      onScriptUpdated(updated);
    } catch (e: any) {
      alert("Error saving script: " + e.message);
    }
  };

  const handleEnhance = async () => {
    setIsEnhancing(true);
    try {
      // First save if needed
      await api.submitScriptText(projectId, content, "text");
      const enhanced = await api.enhanceScript(projectId, instructions);
      onScriptUpdated(enhanced);
    } catch (e: any) {
      alert("Error enhancing script: " + e.message);
    } finally {
      setIsEnhancing(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    try {
      const uploaded = await api.uploadScriptFile(projectId, file);
      setContent(uploaded.raw_content);
      onScriptUpdated(uploaded);
    } catch (err: any) {
      alert("Upload failed: " + err.message);
    } finally {
      setIsUploading(false);
    }
  };

  const handleSimulateVoiceInput = () => {
    setIsRecording(true);
    setTimeout(() => {
      const voiceText = `SCENE 1: INT. OLD STUDY - NIGHT\nRain lashes against the bay windows. Ravi (42) sits at his antique desk, nervously examining a wax-sealed letter.\nHe murmurs: 'Ananya said she burned this...'\nSuddenly a floorboard creaks outside in the hallway.`;
      setContent((prev) => (prev ? prev + "\n\n" + voiceText : voiceText));
      setIsRecording(false);
    }, 1500);
  };

  const enhancedScreenplay = script?.enhanced_content;
  const changes = script?.changes_made || [];

  return (
    <div className="space-y-6">
      {/* Action Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-xl bg-slate-900/80 border border-slate-800">
        <div className="flex flex-wrap items-center gap-3">
          {/* File Upload Button */}
          <label className="flex items-center space-x-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold cursor-pointer border border-slate-700 transition-colors">
            <Upload className="h-4 w-4 text-sky-400" />
            <span>{isUploading ? "Uploading..." : "Upload Script (.txt, .pdf, .docx)"}</span>
            <input
              type="file"
              accept=".txt,.pdf,.docx,.doc,.md"
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>

          {/* Voice Input Button */}
          <button
            onClick={handleSimulateVoiceInput}
            className={`flex items-center space-x-2 px-3 py-2 rounded-lg text-xs font-semibold border transition-colors ${
              isRecording
                ? "bg-red-950/60 text-red-400 border-red-800 animate-pulse"
                : "bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700"
            }`}
          >
            <Mic className="h-4 w-4 text-amber-400" />
            <span>{isRecording ? "Listening & Transcribing..." : "Voice Input"}</span>
          </button>

          <button
            onClick={handleSaveText}
            className="flex items-center space-x-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            <FileCheck className="h-4 w-4 text-emerald-400" />
            <span>Save Draft</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={handleEnhance}
            disabled={isEnhancing || !content.trim()}
            className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white text-xs font-bold shadow-md shadow-sky-600/20 transition-all"
          >
            {isEnhancing ? (
              <RefreshCw className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            <span>Enhance Screenplay</span>
          </button>

          <button
            onClick={onOpenPipeline}
            className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-slate-950 text-xs font-bold shadow-md shadow-emerald-500/20 transition-all"
          >
            <Layers className="h-4 w-4" />
            <span>1-Click Production Pack</span>
          </button>
        </div>
      </div>

      {/* Side-by-Side Screenplay Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Original / Rough Script Editor */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
              Original Script / Rough Story
            </span>
            <span className="text-[11px] text-slate-400">
              {content.split(/\s+/).filter(Boolean).length} words
            </span>
          </div>

          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Type or paste your rough movie story, scene description, or rough draft here..."
            className="w-full h-[520px] p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-slate-200 text-xs font-mono leading-relaxed focus:outline-none focus:border-sky-500 resize-none transition-colors"
          />
        </div>

        {/* Right: Enhanced Screenplay Output */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-sky-400 uppercase tracking-wider font-mono flex items-center space-x-2">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Professionally Enhanced Screenplay</span>
            </span>
            <span className="text-[11px] text-emerald-400 font-semibold">
              {enhancedScreenplay ? "Master-Scene Format Ready" : "Awaiting Enhancement"}
            </span>
          </div>

          <div className="w-full h-[520px] p-5 rounded-xl bg-[#090d16] border border-slate-800 text-slate-100 text-xs screenplay-font overflow-y-auto whitespace-pre-wrap selection:bg-sky-500/30">
            {enhancedScreenplay ? (
              enhancedScreenplay
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-slate-400 text-center p-6 space-y-3 font-sans">
                <Sparkles className="h-8 w-8 text-sky-500/40 animate-pulse" />
                <p className="text-sm font-medium text-slate-400">No enhanced screenplay generated yet.</p>
                <p className="text-xs max-w-sm">
                  Click <strong className="text-sky-400">Enhance Screenplay</strong> to convert your rough text into standard industry screenplay format with sluglines, actions, and character cues.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Changes Made Breakdown */}
      {changes.length > 0 && (
        <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
          <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
            Key Screenplay Enhancements Applied
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {changes.map((ch, idx) => (
              <div key={idx} className="flex items-start space-x-2 text-xs text-slate-300">
                <Check className="h-4 w-4 text-sky-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-sky-300">[{ch.category}]</strong> {ch.change}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
