"use client";

import React, { useState } from "react";
import {
  Calendar,
  Users,
  MapPin,
  Wrench,
  Zap,
  Clock,
  CheckCircle,
  TrendingDown
} from "lucide-react";
import {
  Schedule,
  CastMember,
  CrewMember,
  EquipmentItem,
  OptimizationRecommendation
} from "@/types";

interface ProductionTabProps {
  schedule: Schedule | null;
  cast: CastMember[];
  crew: CrewMember[];
  equipment: EquipmentItem[];
  optimizations: OptimizationRecommendation[];
}

export const ProductionTab: React.FC<ProductionTabProps> = ({
  schedule,
  cast,
  crew,
  equipment,
  optimizations,
}) => {
  const [subTab, setSubTab] = useState<"schedule" | "cast-crew" | "equipment" | "optimizations">("schedule");

  return (
    <div className="space-y-6">
      {/* Sub-navigation pills */}
      <div className="flex items-center space-x-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => setSubTab("schedule")}
          className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            subTab === "schedule"
              ? "bg-sky-500/20 text-sky-400 border border-sky-500/40"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <Calendar className="h-3.5 w-3.5" />
          <span>Shooting Schedule ({schedule?.total_shooting_days || 0} Days)</span>
        </button>

        <button
          onClick={() => setSubTab("cast-crew")}
          className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            subTab === "cast-crew"
              ? "bg-sky-500/20 text-sky-400 border border-sky-500/40"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <Users className="h-3.5 w-3.5" />
          <span>Cast & Crew ({cast.length + crew.length})</span>
        </button>

        <button
          onClick={() => setSubTab("equipment")}
          className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            subTab === "equipment"
              ? "bg-sky-500/20 text-sky-400 border border-sky-500/40"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <Wrench className="h-3.5 w-3.5" />
          <span>Equipment Package ({equipment.length})</span>
        </button>

        <button
          onClick={() => setSubTab("optimizations")}
          className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            subTab === "optimizations"
              ? "bg-sky-500/20 text-sky-400 border border-sky-500/40"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <Zap className="h-3.5 w-3.5 text-amber-400" />
          <span>Optimizations & Savings ({optimizations.length})</span>
        </button>
      </div>

      {/* VIEW 1: SHOOTING SCHEDULE */}
      {subTab === "schedule" && (
        <div className="space-y-4">
          {schedule?.optimization_notes && (
            <div className="p-3.5 rounded-xl bg-sky-950/30 border border-sky-800/40 text-xs text-sky-300 flex items-center space-x-2">
              <CheckCircle className="h-4 w-4 text-sky-400 shrink-0" />
              <span>{schedule.optimization_notes}</span>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {schedule?.days.map((day) => (
              <div
                key={day.day_number}
                className="p-5 rounded-xl bg-slate-900/80 border border-slate-800 space-y-3"
              >
                <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
                  <span className="font-bold text-white text-xs font-mono">{day.date_label}</span>
                  <span className="text-xs text-slate-400 flex items-center space-x-1">
                    <Clock className="h-3 w-3 text-slate-400" />
                    <span>{day.estimated_hours} Hours Call</span>
                  </span>
                </div>

                <div className="space-y-2 text-xs">
                  <div>
                    <span className="text-[10px] uppercase font-mono text-slate-400 block">Location:</span>
                    <span className="font-semibold text-emerald-400 flex items-center space-x-1 mt-0.5">
                      <MapPin className="h-3 w-3" />
                      <span>{day.location_name}</span>
                    </span>
                  </div>

                  <div>
                    <span className="text-[10px] uppercase font-mono text-slate-400 block">Scenes:</span>
                    <div className="flex flex-wrap gap-1.5 mt-0.5">
                      {day.scene_ids.map((scId, idx) => (
                        <span key={idx} className="px-2 py-0.5 rounded bg-sky-950/60 text-sky-300 font-mono text-[11px] border border-sky-900">
                          {scId}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div>
                    <span className="text-[10px] uppercase font-mono text-slate-400 block">Required Talent:</span>
                    <p className="text-slate-300 mt-0.5">{day.character_names.join(", ") || "None"}</p>
                  </div>

                  <div>
                    <span className="text-[10px] uppercase font-mono text-slate-400 block">Equipment & Rig:</span>
                    <p className="text-slate-400 text-[11px] mt-0.5">{day.equipment_summary}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* VIEW 2: CAST & CREW */}
      {subTab === "cast-crew" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Cast */}
          <div className="p-5 rounded-xl bg-slate-900/80 border border-slate-800 space-y-4">
            <h4 className="text-xs font-bold text-sky-400 uppercase tracking-wider font-mono">
              Cast & Actor Requirements ({cast.length})
            </h4>
            <div className="divide-y divide-slate-800/60">
              {cast.map((c, idx) => (
                <div key={idx} className="py-3 flex items-center justify-between text-xs">
                  <div>
                    <p className="font-bold text-white">{c.character_name}</p>
                    <p className="text-[11px] text-slate-400">{c.role_type} • Suggested: {c.actor_suggested}</p>
                  </div>
                  <span className="font-mono text-slate-300 bg-slate-800 px-2 py-1 rounded text-[11px]">
                    {c.shooting_days} days
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Crew */}
          <div className="p-5 rounded-xl bg-slate-900/80 border border-slate-800 space-y-4">
            <h4 className="text-xs font-bold text-indigo-400 uppercase tracking-wider font-mono">
              Production Crew Staffing ({crew.length})
            </h4>
            <div className="divide-y divide-slate-800/60">
              {crew.map((cr, idx) => (
                <div key={idx} className="py-3 flex items-center justify-between text-xs">
                  <div>
                    <p className="font-bold text-white">{cr.role}</p>
                    <p className="text-[11px] text-slate-400">{cr.department} • {cr.notes}</p>
                  </div>
                  <span className="font-mono text-slate-300 bg-slate-800 px-2 py-1 rounded text-[11px]">
                    {cr.days_required} days
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* VIEW 3: EQUIPMENT */}
      {subTab === "equipment" && (
        <div className="rounded-xl bg-slate-900/80 border border-slate-800 overflow-hidden">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950 font-mono text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="p-3.5">Category</th>
                <th className="p-3.5">Equipment Package</th>
                <th className="p-3.5">Quantity</th>
                <th className="p-3.5">Daily Rental Rate</th>
                <th className="p-3.5">Technical Specs / Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {equipment.map((eq, idx) => (
                <tr key={idx} className="hover:bg-slate-800/30">
                  <td className="p-3.5">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-sky-300 font-medium text-[11px]">
                      {eq.category}
                    </span>
                  </td>
                  <td className="p-3.5 font-semibold text-slate-200">{eq.item_name}</td>
                  <td className="p-3.5 font-mono text-slate-300">{eq.quantity}</td>
                  <td className="p-3.5 font-mono text-emerald-400">₹{eq.daily_rate.toLocaleString("en-IN")}</td>
                  <td className="p-3.5 text-slate-400 text-[11px]">{eq.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* VIEW 4: OPTIMIZATIONS */}
      {subTab === "optimizations" && (
        <div className="space-y-4">
          {optimizations.map((opt) => (
            <div
              key={opt.id}
              className="p-5 rounded-xl bg-slate-900/80 border border-slate-800 space-y-3"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                <span className="px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/30 font-mono text-xs font-bold">
                  {opt.category} Optimization
                </span>
                <span className="flex items-center space-x-1 font-mono text-xs font-bold text-emerald-400">
                  <TrendingDown className="h-4 w-4" />
                  <span>Potential Savings: {opt.potential_savings}</span>
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800/60">
                  <span className="text-[10px] uppercase font-mono text-slate-400 block">Current Plan:</span>
                  <p className="text-slate-300 mt-0.5">{opt.current_plan}</p>
                </div>
                <div className="p-3 rounded-lg bg-emerald-950/20 border border-emerald-800/30">
                  <span className="text-[10px] uppercase font-mono text-emerald-400 block">Suggested Optimized Plan:</span>
                  <p className="text-emerald-200 font-medium mt-0.5">{opt.suggested_plan}</p>
                </div>
              </div>

              <p className="text-xs text-slate-400 italic">
                <strong className="text-slate-300 not-italic">Strategic Reason:</strong> {opt.reason}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
