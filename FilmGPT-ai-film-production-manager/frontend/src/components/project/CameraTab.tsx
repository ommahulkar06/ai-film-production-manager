"use client";

import React, { useState } from "react";
import { Camera, Compass, Eye, Sparkles, Video, HelpCircle } from "lucide-react";
import { Shot } from "@/types";

interface CameraTabProps {
  cameraPlan: Array<{
    scene_id: string;
    scene_number: number;
    heading: string;
    location: string;
    time: string;
    shots: Shot[];
  }>;
}

export const CameraTab: React.FC<CameraTabProps> = ({ cameraPlan }) => {
  const [selectedSceneIndex, setSelectedSceneIndex] = useState<number>(0);

  if (!cameraPlan || cameraPlan.length === 0) {
    return (
      <div className="p-12 text-center text-slate-400 border border-dashed border-slate-800 rounded-xl space-y-3">
        <Camera className="h-8 w-8 mx-auto text-slate-600" />
        <p className="text-sm">No camera plan generated yet.</p>
        <p className="text-xs">Run the master production package to plan shots with RAG cinematography reasoning.</p>
      </div>
    );
  }

  const currentScene = cameraPlan[selectedSceneIndex] || cameraPlan[0];

  return (
    <div className="space-y-6">
      {/* Scene Selector Strip */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-2 border-b border-slate-800">
        {cameraPlan.map((sc, idx) => (
          <button
            key={sc.scene_id}
            onClick={() => setSelectedSceneIndex(idx)}
            className={`px-3 py-2 rounded-lg text-xs font-semibold whitespace-nowrap transition-all ${
              selectedSceneIndex === idx
                ? "bg-sky-500/15 text-sky-400 border border-sky-500/40 font-bold"
                : "bg-slate-900/60 text-slate-400 hover:text-slate-200 border border-slate-800"
            }`}
          >
            {sc.scene_id}: Scene {sc.scene_number}
          </button>
        ))}
      </div>

      {/* Selected Scene Header */}
      <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-xs font-mono font-bold text-sky-400 uppercase tracking-wider">
            {currentScene.scene_id} // {currentScene.shots.length} Planned Shots
          </span>
          <h3 className="text-sm font-bold text-white font-mono mt-0.5">{currentScene.heading}</h3>
        </div>
        <div className="text-xs text-slate-400">
          Location: <span className="text-slate-200 font-semibold">{currentScene.location}</span> • Time:{" "}
          <span className="text-slate-200 font-semibold">{currentScene.time}</span>
        </div>
      </div>

      {/* Shot Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {currentScene.shots.map((sh) => (
          <div
            key={sh.id || sh.shot_number}
            className="p-5 rounded-xl bg-slate-900/90 border border-slate-800 hover:border-slate-700 transition-all space-y-3.5"
          >
            {/* Shot Title & Badges */}
            <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
              <div className="flex items-center space-x-2">
                <span className="px-2 py-0.5 rounded bg-sky-500/20 text-sky-300 font-mono text-xs font-bold border border-sky-500/30">
                  Shot #{sh.shot_number}
                </span>
                <span className="text-xs font-bold text-white">{sh.shot_type}</span>
              </div>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                {sh.lens}
              </span>
            </div>

            {/* Camera Technical Specs Grid */}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2 rounded bg-slate-950/60 border border-slate-800/60">
                <span className="text-[10px] text-slate-400 uppercase font-mono block">Angle:</span>
                <span className="font-semibold text-sky-300">{sh.camera_angle}</span>
              </div>
              <div className="p-2 rounded bg-slate-950/60 border border-slate-800/60">
                <span className="text-[10px] text-slate-400 uppercase font-mono block">Movement:</span>
                <span className="font-semibold text-emerald-300">{sh.camera_movement}</span>
              </div>
              <div className="p-2 rounded bg-slate-950/60 border border-slate-800/60">
                <span className="text-[10px] text-slate-400 uppercase font-mono block">Depth of Field:</span>
                <span className="text-slate-300">{sh.depth_of_field}</span>
              </div>
              <div className="p-2 rounded bg-slate-950/60 border border-slate-800/60">
                <span className="text-[10px] text-slate-400 uppercase font-mono block">Subject:</span>
                <span className="text-slate-300 truncate block">{sh.subject}</span>
              </div>
            </div>

            {/* Composition & Lighting */}
            <div className="space-y-1.5 text-xs text-slate-300">
              <p>
                <strong className="text-slate-400">Composition:</strong> {sh.composition}
              </p>
              <p>
                <strong className="text-slate-400">Lighting Setup:</strong> {sh.lighting}
              </p>
              <p>
                <strong className="text-slate-400">Dramatic Purpose:</strong> {sh.purpose}
              </p>
            </div>

            {/* Cinematography Rationale (RAG Grounded) */}
            <div className="p-3 rounded-lg bg-sky-950/30 border border-sky-800/40 text-xs text-sky-200 space-y-1">
              <div className="flex items-center space-x-1.5 text-[10px] uppercase font-bold tracking-wider text-sky-400 font-mono">
                <Compass className="h-3 w-3" />
                <span>Cinematography Rationale:</span>
              </div>
              <p className="leading-relaxed italic">"{sh.reason}"</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
