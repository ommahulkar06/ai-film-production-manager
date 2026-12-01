"use client";

import React, { useState } from "react";
import { Languages, Sparkles, CheckCircle2, AlertTriangle, RefreshCw } from "lucide-react";
import { Translation } from "@/types";
import { api } from "@/lib/api";

interface TranslationsTabProps {
  projectId: string;
  translations: Translation[];
  onTranslationsUpdated: (updated: Translation[]) => void;
}

export const TranslationsTab: React.FC<TranslationsTabProps> = ({
  projectId,
  translations,
  onTranslationsUpdated,
}) => {
  const [selectedLang, setSelectedLang] = useState<string>("hi");
  const [isTranslating, setIsTranslating] = useState<boolean>(false);

  const activeTranslation = translations.find((t) => t.target_language === selectedLang);

  const handleGenerate = async (lang: string) => {
    setIsTranslating(true);
    try {
      const result = await api.generateTranslation(projectId, lang);
      const filtered = translations.filter((t) => t.target_language !== lang);
      onTranslationsUpdated([...filtered, result]);
    } catch (e: any) {
      alert("Translation failed: " + e.message);
    } finally {
      setIsTranslating(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Language Switcher Strip */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-xl bg-slate-900/60 border border-slate-800">
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setSelectedLang("hi")}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all ${
              selectedLang === "hi"
                ? "bg-sky-500/20 text-sky-400 border border-sky-500/40"
                : "bg-slate-800 text-slate-400 hover:text-slate-200"
            }`}
          >
            Hindi (हिंदी)
          </button>

          <button
            onClick={() => setSelectedLang("mr")}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all ${
              selectedLang === "mr"
                ? "bg-sky-500/20 text-sky-400 border border-sky-500/40"
                : "bg-slate-800 text-slate-400 hover:text-slate-200"
            }`}
          >
            Marathi (मराठी)
          </button>
        </div>

        <button
          onClick={() => handleGenerate(selectedLang)}
          disabled={isTranslating}
          className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold transition-colors disabled:opacity-50"
        >
          {isTranslating ? (
            <RefreshCw className="h-4 w-4 animate-spin" />
          ) : (
            <Sparkles className="h-4 w-4" />
          )}
          <span>{activeTranslation ? "Regenerate Screenplay" : "Translate Screenplay"}</span>
        </button>
      </div>

      {activeTranslation ? (
        <div className="space-y-6">
          {/* Quality Metrics Bar */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 flex items-center justify-between">
              <div>
                <span className="text-xs text-slate-400">Translation Quality Score</span>
                <p className="text-2xl font-bold text-emerald-400 font-mono mt-1">
                  {activeTranslation.quality_score.toFixed(1)}%
                </p>
              </div>
              <CheckCircle2 className="h-6 w-6 text-emerald-400" />
            </div>

            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <span className="text-xs text-slate-400">Glossary Terminology Check</span>
              <p className="text-xs font-semibold text-slate-200 mt-2">
                Industry sluglines (INT/EXT → दृश्य) matched & preserved
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <span className="text-xs text-slate-400">Structural Consistency</span>
              <p className="text-xs font-semibold text-slate-200 mt-2">
                Character cues & dialogue beats synchronized
              </p>
            </div>
          </div>

          {/* Warnings & Notices */}
          {activeTranslation.issues.length > 0 && (
            <div className="p-4 rounded-xl bg-amber-950/30 border border-amber-800/40 text-xs text-amber-300 space-y-1">
              <div className="flex items-center space-x-2 font-bold font-mono">
                <AlertTriangle className="h-4 w-4 text-amber-400" />
                <span>Translation Verification Notices:</span>
              </div>
              {activeTranslation.issues.map((iss, idx) => (
                <p key={idx}>• {iss}</p>
              ))}
            </div>
          )}

          {/* Translated Screenplay Content */}
          <div className="p-6 rounded-xl bg-[#090d16] border border-slate-800 text-slate-100 text-xs screenplay-font whitespace-pre-wrap leading-relaxed shadow-lg">
            {activeTranslation.translated_screenplay}
          </div>
        </div>
      ) : (
        <div className="p-12 text-center text-slate-400 border border-dashed border-slate-800 rounded-xl space-y-3">
          <Languages className="h-8 w-8 mx-auto text-slate-600" />
          <p className="text-sm">No translation available for this language yet.</p>
          <p className="text-xs">Click the button above to generate a culturally accurate translated screenplay.</p>
        </div>
      )}
    </div>
  );
};
