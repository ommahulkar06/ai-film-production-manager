"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { Film, Sparkles, ArrowRight, Save, Clock, Globe } from "lucide-react";
import { api } from "@/lib/api";

export default function NewProjectWizardPage() {
  const router = useRouter();
  const [submitting, setSubmitting] = useState(false);

  // Wizard fields
  const [title, setTitle] = useState("");
  const [genre, setGenre] = useState("Drama / Psychological Thriller");
  const [primaryLanguage, setPrimaryLanguage] = useState("en");
  const [additionalLanguages, setAdditionalLanguages] = useState<string[]>(["hi", "mr"]);
  const [targetDuration, setTargetDuration] = useState(15);
  const [estimatedRuntime, setEstimatedRuntime] = useState(15);
  const [productionType, setProductionType] = useState("Short Film");
  const [budgetRange, setBudgetRange] = useState("₹2,50,000 - ₹5,00,000");
  const [countryRegion, setCountryRegion] = useState("India (Maharashtra / Mumbai)");
  const [productionScale, setProductionScale] = useState("Independent Festival Tier");
  const [targetAudience, setTargetAudience] = useState("Film Festival Circuit & OTT Anthology");

  const handleSubmit = async (e: React.FormEvent, isDraft: boolean = false) => {
    e.preventDefault();
    if (!title.trim()) {
      alert("Please enter a project title.");
      return;
    }

    setSubmitting(true);
    try {
      const created = await api.createProject({
        title,
        genre,
        primary_language: primaryLanguage,
        additional_languages: additionalLanguages,
        target_duration: targetDuration,
        estimated_runtime: estimatedRuntime,
        production_type: productionType,
        budget_range: budgetRange,
        country_region: countryRegion,
        production_scale: productionScale,
        target_audience: targetAudience,
        status: isDraft ? "draft" : "ready"
      });

      // Submit sample starting script so pipeline can run immediately
      await api.submitScriptText(
        created.id,
        `SCENE 1: INT. STUDY - NIGHT\nRain lashes against the window. The protagonist sits at an antique desk examining a confidential document.`,
        "text"
      );

      router.push(`/projects/${created.id}`);
    } catch (err: any) {
      alert("Failed to create project: " + err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const toggleLanguage = (lang: string) => {
    if (additionalLanguages.includes(lang)) {
      setAdditionalLanguages(additionalLanguages.filter((l) => l !== lang));
    } else {
      setAdditionalLanguages([...additionalLanguages, lang]);
    }
  };

  return (
    <div className="min-h-screen bg-[#070a11] text-slate-100 flex flex-col">
      <Navbar />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar activeTab="projects" />

        <main className="flex-1 p-6 overflow-y-auto max-w-4xl mx-auto w-full space-y-6">
          {/* Header */}
          <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
            <div className="flex items-center space-x-2 text-sky-400 text-xs font-mono font-bold uppercase">
              <Film className="h-4 w-4" />
              <span>Project Creation Wizard</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Initialize New Film Production Dossier</h1>
            <p className="text-xs text-slate-400">
              Configure parameters to guide AI screenplay enhancement, regional budget benchmarking, and shot planning.
            </p>
          </div>

          {/* Form */}
          <form
            onSubmit={(e) => handleSubmit(e, false)}
            className="p-8 rounded-2xl bg-slate-900/90 border border-slate-800 shadow-xl space-y-6"
          >
            {/* Project Title */}
            <div>
              <label className="text-xs font-bold text-slate-300 uppercase tracking-wider font-mono block mb-1.5">
                Project Title *
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Shadows in the Monsoon"
                className="w-full px-4 py-3 rounded-xl bg-slate-950 border border-slate-800 text-sm text-slate-100 focus:outline-none focus:border-sky-500 transition-colors font-medium"
                required
              />
            </div>

            {/* Genre & Production Type */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Genre</label>
                <select
                  value={genre}
                  onChange={(e) => setGenre(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                >
                  <option value="Drama / Psychological Thriller">Drama / Psychological Thriller</option>
                  <option value="Neo-Noir Mystery">Neo-Noir Mystery</option>
                  <option value="Sci-Fi / Cyberpunk">Sci-Fi / Cyberpunk</option>
                  <option value="Action / Crime Thriller">Action / Crime Thriller</option>
                  <option value="Historical Period Drama">Historical Period Drama</option>
                  <option value="Comedy / Satire">Comedy / Satire</option>
                </select>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Production Type</label>
                <select
                  value={productionType}
                  onChange={(e) => setProductionType(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                >
                  <option value="Short Film">Short Film (Festival / Digital)</option>
                  <option value="Feature Film">Independent Feature Film</option>
                  <option value="Web Series Episode">Web Series Pilot / Episode</option>
                  <option value="Commercial / Proof of Concept">Commercial / Proof of Concept</option>
                </select>
              </div>
            </div>

            {/* Languages */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Primary Script Language</label>
                <select
                  value={primaryLanguage}
                  onChange={(e) => setPrimaryLanguage(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                >
                  <option value="en">English (Universal Format)</option>
                  <option value="hi">Hindi (हिंदी)</option>
                  <option value="mr">Marathi (मराठी)</option>
                </select>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Additional Target Languages</label>
                <div className="flex items-center space-x-3 pt-2">
                  <label className="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={additionalLanguages.includes("hi")}
                      onChange={() => toggleLanguage("hi")}
                      className="rounded border-slate-700 text-sky-500"
                    />
                    <span>Hindi (हिंदी)</span>
                  </label>

                  <label className="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={additionalLanguages.includes("mr")}
                      onChange={() => toggleLanguage("mr")}
                      className="rounded border-slate-700 text-sky-500"
                    />
                    <span>Marathi (मराठी)</span>
                  </label>
                </div>
              </div>
            </div>

            {/* Duration & Budget */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Target Duration (Minutes)</label>
                <input
                  type="number"
                  min="1"
                  max="240"
                  value={targetDuration}
                  onChange={(e) => {
                    setTargetDuration(Number(e.target.value));
                    setEstimatedRuntime(Number(e.target.value));
                  }}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Budget Target (INR ₹)</label>
                <input
                  type="text"
                  value={budgetRange}
                  onChange={(e) => setBudgetRange(e.target.value)}
                  placeholder="₹2,00,000 - ₹5,00,000"
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Production Scale</label>
                <select
                  value={productionScale}
                  onChange={(e) => setProductionScale(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                >
                  <option value="Micro-Budget Guerilla">Micro-Budget Guerilla</option>
                  <option value="Independent Festival Tier">Independent Festival Tier</option>
                  <option value="Mid-Level Studio Indie">Mid-Level Studio Indie</option>
                  <option value="High-End Commercial Standard">High-End Commercial Standard</option>
                </select>
              </div>
            </div>

            {/* Country/Region & Target Audience */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Country / Filming Region</label>
                <input
                  type="text"
                  value={countryRegion}
                  onChange={(e) => setCountryRegion(e.target.value)}
                  placeholder="e.g. India (Maharashtra / Mumbai)"
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">Target Audience</label>
                <input
                  type="text"
                  value={targetAudience}
                  onChange={(e) => setTargetAudience(e.target.value)}
                  placeholder="e.g. Film Festivals, Digital Premiere"
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500"
                />
              </div>
            </div>

            {/* Action Buttons */}
            <div className="pt-6 border-t border-slate-800 flex flex-wrap items-center justify-between gap-4">
              <button
                type="button"
                onClick={(e) => handleSubmit(e, true)}
                disabled={submitting}
                className="flex items-center space-x-2 px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs border border-slate-700 transition-colors"
              >
                <Save className="h-4 w-4" />
                <span>Save Draft & Continue Later</span>
              </button>

              <button
                type="submit"
                disabled={submitting}
                className="flex items-center space-x-2 px-6 py-2.5 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs shadow-lg shadow-sky-500/25 transition-all hover:scale-[1.02]"
              >
                <span>{submitting ? "Creating Project..." : "Create Project & Open Studio"}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </form>
        </main>
      </div>
    </div>
  );
}
