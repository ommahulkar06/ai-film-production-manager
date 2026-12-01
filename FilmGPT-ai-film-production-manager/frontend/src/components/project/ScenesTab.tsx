"use client";

import React, { useState } from "react";
import {
  Clapperboard,
  Clock,
  MapPin,
  Users,
  Package,
  Shirt,
  Sun,
  Volume2,
  Sparkles,
  Search,
  Filter
} from "lucide-react";
import { Scene } from "@/types";

interface ScenesTabProps {
  scenes: Scene[];
}

export const ScenesTab: React.FC<ScenesTabProps> = ({ scenes }) => {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedDifficulty, setSelectedDifficulty] = useState<string>("ALL");

  const filteredScenes = scenes.filter((s) => {
    const matchesSearch =
      s.heading.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.location_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.characters.some((c) => c.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesDifficulty =
      selectedDifficulty === "ALL" || s.difficulty.toUpperCase() === selectedDifficulty;

    return matchesSearch && matchesDifficulty;
  });

  return (
    <div className="space-y-6">
      {/* Header and Filter Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-xl bg-slate-900/60 border border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
            Scene Breakdown ({scenes.length} Total Scenes)
          </h3>
          <p className="text-xs text-slate-400">
            Comprehensive production requirements segmented from screenplay
          </p>
        </div>

        <div className="flex items-center space-x-3">
          {/* Search */}
          <div className="relative">
            <Search className="h-3.5 w-3.5 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search scene, location, character..."
              className="pl-9 pr-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-sky-500 w-60"
            />
          </div>

          {/* Difficulty Filter */}
          <select
            value={selectedDifficulty}
            onChange={(e) => setSelectedDifficulty(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-300 focus:outline-none focus:border-sky-500"
          >
            <option value="ALL">All Difficulties</option>
            <option value="LOW">Low Difficulty</option>
            <option value="MEDIUM">Medium Difficulty</option>
            <option value="HIGH">High Difficulty</option>
          </select>
        </div>
      </div>

      {/* Scene Cards List */}
      <div className="space-y-4">
        {filteredScenes.length === 0 ? (
          <div className="p-12 text-center text-slate-400 border border-dashed border-slate-800 rounded-xl">
            <Clapperboard className="h-8 w-8 mx-auto text-slate-600 mb-2" />
            <p className="text-sm">No scenes match your filter criteria.</p>
          </div>
        ) : (
          filteredScenes.map((sc) => {
            const isHigh = sc.difficulty.toLowerCase() === "high";
            const isMedium = sc.difficulty.toLowerCase() === "medium";

            return (
              <div
                key={sc.id || sc.scene_id}
                className="p-5 rounded-xl bg-slate-900/80 border border-slate-800 hover:border-slate-700 transition-all space-y-4"
              >
                {/* Scene Header */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
                  <div className="flex items-center space-x-3">
                    <span className="font-mono text-xs font-bold px-2 py-1 rounded bg-sky-500/10 text-sky-400 border border-sky-500/30">
                      {sc.scene_id}
                    </span>
                    <h4 className="text-sm font-bold text-white font-mono">{sc.heading}</h4>
                  </div>

                  <div className="flex items-center space-x-3">
                    <span className="text-xs text-slate-400 flex items-center space-x-1">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      <span>{sc.duration_estimate}</span>
                    </span>

                    <span
                      className={`text-[11px] font-semibold px-2 py-0.5 rounded border uppercase ${
                        isHigh
                          ? "bg-red-950/40 text-red-400 border-red-800/60"
                          : isMedium
                          ? "bg-amber-950/40 text-amber-400 border-amber-800/60"
                          : "bg-emerald-950/40 text-emerald-400 border-emerald-800/60"
                      }`}
                    >
                      {sc.difficulty} Difficulty
                    </span>
                  </div>
                </div>

                {/* Dramatic Action Description */}
                {sc.action_description && (
                  <p className="text-xs text-slate-300 italic bg-slate-950/40 p-3 rounded-lg border border-slate-800/40">
                    "{sc.action_description}"
                  </p>
                )}

                {/* Key Metadata Pills Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 text-xs">
                  {/* Characters */}
                  <div className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/60 space-y-1">
                    <div className="text-[11px] font-mono text-slate-400 flex items-center space-x-1.5">
                      <Users className="h-3.5 w-3.5 text-sky-400" />
                      <span>Characters:</span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {sc.characters.map((ch, idx) => (
                        <span key={idx} className="bg-sky-950/50 text-sky-300 px-1.5 py-0.5 rounded text-[11px]">
                          {ch}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Props */}
                  <div className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/60 space-y-1">
                    <div className="text-[11px] font-mono text-slate-400 flex items-center space-x-1.5">
                      <Package className="h-3.5 w-3.5 text-amber-400" />
                      <span>Props:</span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {sc.props.length > 0 ? (
                        sc.props.map((p, idx) => (
                          <span key={idx} className="bg-amber-950/40 text-amber-300 px-1.5 py-0.5 rounded text-[11px]">
                            {p}
                          </span>
                        ))
                      ) : (
                        <span className="text-slate-400">None specified</span>
                      )}
                    </div>
                  </div>

                  {/* Lighting Needs */}
                  <div className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/60 space-y-1">
                    <div className="text-[11px] font-mono text-slate-400 flex items-center space-x-1.5">
                      <Sun className="h-3.5 w-3.5 text-yellow-400" />
                      <span>Lighting Design:</span>
                    </div>
                    <p className="text-slate-300 text-[11px]">{sc.lighting_needs}</p>
                  </div>

                  {/* Sound & SFX */}
                  <div className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/60 space-y-1">
                    <div className="text-[11px] font-mono text-slate-400 flex items-center space-x-1.5">
                      <Volume2 className="h-3.5 w-3.5 text-indigo-400" />
                      <span>Audio & Sound FX:</span>
                    </div>
                    <p className="text-slate-300 text-[11px]">{sc.sound_needs}</p>
                  </div>

                  {/* Special Equipment */}
                  <div className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/60 space-y-1">
                    <div className="text-[11px] font-mono text-slate-400 flex items-center space-x-1.5">
                      <Sparkles className="h-3.5 w-3.5 text-purple-400" />
                      <span>Special Equipment:</span>
                    </div>
                    <p className="text-slate-300 text-[11px]">{sc.special_equipment}</p>
                  </div>

                  {/* Continuity Requirements */}
                  <div className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/60 space-y-1">
                    <div className="text-[11px] font-mono text-slate-400 flex items-center space-x-1.5">
                      <Shirt className="h-3.5 w-3.5 text-rose-400" />
                      <span>Continuity Anchor:</span>
                    </div>
                    <p className="text-slate-300 text-[11px]">{sc.continuity_requirements}</p>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
