"use client";

import React from "react";
import { Download, FileText, PackageCheck, CheckCircle2, FileDown, Archive } from "lucide-react";
import { Project, Budget, Schedule } from "@/types";
import { api } from "@/lib/api";

interface ExportTabProps {
  project: Project;
  budget: Budget | null;
  schedule: Schedule | null;
  sceneCount: number;
}

export const ExportTab: React.FC<ExportTabProps> = ({
  project,
  budget,
  schedule,
  sceneCount,
}) => {
  const assetsIncluded = [
    "Professionally Enhanced Master Screenplay",
    "Multilingual Screenplay (Hindi & Marathi)",
    "Complete Scene Breakdown & Sluglines",
    "Camera & Shot List with Cinematography Rationale",
    "Character Profiles & Speaking Cues",
    "Cast & Crew Staffing Requirements",
    "Location Breakdowns & Relocation Minimization",
    "Hero Props & Wardrobe Requirements",
    "Technical Equipment Rental Inventory",
    "Location-Clustered Shooting Schedule",
    "Deterministic Budget Report (INR ₹)",
    "Cinematic Storyboard Director Keyframes",
    "Cross-Scene Continuity Audit",
    "Cost & Schedule Optimization Recommendations",
    "AI Quality & Empirical Benchmark Evaluation Report"
  ];

  return (
    <div className="space-y-6">
      {/* Download Action Cards */}
      <div className="p-6 rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900 to-sky-950/40 border border-slate-800 shadow-xl space-y-5">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 rounded-xl bg-sky-500/10 text-sky-400 border border-sky-500/30">
            <PackageCheck className="h-6 w-6" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Final Production Package Delivery</h3>
            <p className="text-xs text-slate-400">
              Download the complete pre-production and production dossier formatted for studio producers & department heads.
            </p>
          </div>
        </div>

        {/* 3 Download Buttons */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <a
            href={api.getExportPdfUrl(project.id)}
            download
            className="flex items-center justify-center space-x-2.5 p-4 rounded-xl bg-slate-800/90 hover:bg-sky-500 hover:text-slate-950 text-white font-bold text-xs border border-slate-700 transition-all shadow-md group"
          >
            <FileDown className="h-4 w-4 text-sky-400 group-hover:text-slate-950" />
            <span>Download PDF Package</span>
          </a>

          <a
            href={api.getExportDocxUrl(project.id)}
            download
            className="flex items-center justify-center space-x-2.5 p-4 rounded-xl bg-slate-800/90 hover:bg-indigo-500 hover:text-white text-white font-bold text-xs border border-slate-700 transition-all shadow-md group"
          >
            <FileText className="h-4 w-4 text-indigo-400 group-hover:text-white" />
            <span>Download DOCX (Word)</span>
          </a>

          <a
            href={api.getExportZipUrl(project.id)}
            download
            className="flex items-center justify-center space-x-2.5 p-4 rounded-xl bg-slate-800/90 hover:bg-emerald-500 hover:text-slate-950 text-white font-bold text-xs border border-slate-700 transition-all shadow-md group"
          >
            <Archive className="h-4 w-4 text-emerald-400 group-hover:text-slate-950" />
            <span>Download Complete ZIP Bundle</span>
          </a>
        </div>
      </div>

      {/* Package Contents Checklist */}
      <div className="p-6 rounded-xl bg-slate-900/80 border border-slate-800 space-y-4">
        <h4 className="text-xs font-bold text-white uppercase tracking-wider font-mono border-b border-slate-800 pb-2.5">
          Pack Manifest — 15 Verified Film Production Documents Included
        </h4>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {assetsIncluded.map((item, idx) => (
            <div key={idx} className="flex items-center space-x-2.5 text-slate-300">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
              <span>{item}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
