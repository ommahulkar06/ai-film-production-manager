"use client";

import React, { useState } from "react";
import {
  Image as ImageIcon,
  RefreshCw,
  Trash2,
  Download,
  Maximize2,
  Camera,
  Sparkles,
  X
} from "lucide-react";
import { StoryboardFrame } from "@/types";
import { api } from "@/lib/api";

interface StoryboardTabProps {
  projectId: string;
  frames: StoryboardFrame[];
  onFrameUpdated: (updatedFrames: StoryboardFrame[]) => void;
}

export const StoryboardTab: React.FC<StoryboardTabProps> = ({
  projectId,
  frames,
  onFrameUpdated,
}) => {
  const [regeneratingId, setRegeneratingId] = useState<string | null>(null);
  const [activeZoomFrame, setActiveZoomFrame] = useState<StoryboardFrame | null>(null);

  const handleRegenerate = async (frameId: string) => {
    setRegeneratingId(frameId);
    try {
      const refreshed = await api.regenerateStoryboardFrame(projectId, frameId);
      const updatedList = frames.map((f) => (f.id === frameId ? refreshed : f));
      onFrameUpdated(updatedList);
    } catch (e: any) {
      alert("Regeneration failed: " + e.message);
    } finally {
      setRegeneratingId(null);
    }
  };

  const handleDelete = async (frameId: string) => {
    if (!confirm("Are you sure you want to remove this storyboard frame?")) return;
    try {
      await api.deleteStoryboardFrame(projectId, frameId);
      onFrameUpdated(frames.filter((f) => f.id !== frameId));
    } catch (e: any) {
      alert("Delete failed: " + e.message);
    }
  };

  if (frames.length === 0) {
    return (
      <div className="p-12 text-center text-slate-400 border border-dashed border-slate-800 rounded-xl space-y-3">
        <ImageIcon className="h-8 w-8 mx-auto text-slate-600" />
        <p className="text-sm">No storyboard frames generated yet.</p>
        <p className="text-xs">Run the master production package to synthesize 2.39:1 widescreen keyframes.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between p-4 rounded-xl bg-slate-900/60 border border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
            Cinematic Storyboard Deck ({frames.length} Keyframes)
          </h3>
          <p className="text-xs text-slate-400">
            Anamorphic 2.39:1 director keyframes with rule-of-thirds reticles and lighting notes
          </p>
        </div>
      </div>

      {/* Frame Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {frames.map((frame) => {
          const isBusy = regeneratingId === frame.id;

          return (
            <div
              key={frame.id}
              className="rounded-xl bg-slate-900/90 border border-slate-800 hover:border-slate-700 overflow-hidden shadow-lg transition-all flex flex-col justify-between"
            >
              {/* Visual Frame Image */}
              <div className="relative aspect-video bg-black/90 group overflow-hidden">
                {frame.image_url ? (
                  <img
                    src={frame.image_url}
                    alt={frame.visual_description}
                    className="w-full h-full object-cover transition-transform group-hover:scale-105 duration-300"
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-slate-400">
                    <ImageIcon className="h-8 w-8 text-slate-600" />
                  </div>
                )}

                {/* Overlay actions on hover */}
                <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center space-x-3 p-4">
                  <button
                    onClick={() => setActiveZoomFrame(frame)}
                    className="p-2 rounded-lg bg-slate-800/90 text-white hover:bg-sky-500 hover:text-slate-950 transition-colors"
                    title="Zoom Frame"
                  >
                    <Maximize2 className="h-4 w-4" />
                  </button>

                  <button
                    onClick={() => handleRegenerate(frame.id)}
                    disabled={isBusy}
                    className="p-2 rounded-lg bg-slate-800/90 text-white hover:bg-sky-500 hover:text-slate-950 transition-colors"
                    title="Regenerate Frame"
                  >
                    <RefreshCw className={`h-4 w-4 ${isBusy ? "animate-spin" : ""}`} />
                  </button>

                  <a
                    href={frame.image_url || "#"}
                    download={`storyboard_${frame.scene_id}_shot_${frame.shot_number}.svg`}
                    className="p-2 rounded-lg bg-slate-800/90 text-white hover:bg-emerald-500 hover:text-slate-950 transition-colors"
                    title="Download Frame"
                  >
                    <Download className="h-4 w-4" />
                  </a>

                  <button
                    onClick={() => handleDelete(frame.id)}
                    className="p-2 rounded-lg bg-slate-800/90 text-white hover:bg-red-500 hover:text-white transition-colors"
                    title="Delete Frame"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                {/* Top Badge Overlay */}
                <div className="absolute top-2.5 left-2.5">
                  <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-black/70 backdrop-blur-md text-sky-400 border border-sky-400/40">
                    {frame.scene_id} // SHOT #{frame.shot_number}
                  </span>
                </div>
              </div>

              {/* Card Meta Body */}
              <div className="p-4 space-y-2.5 text-xs flex-1 flex flex-col justify-between">
                <div>
                  <p className="text-slate-200 font-medium line-clamp-2">{frame.visual_description}</p>
                </div>

                <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-400 font-mono">
                  <span>{frame.camera}</span>
                  <span className="text-amber-400 font-semibold">{frame.angle}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Frame Zoom Modal */}
      {activeZoomFrame && (
        <div className="fixed inset-0 z-50 bg-black/90 backdrop-blur-md flex items-center justify-center p-4">
          <div className="relative max-w-4xl w-full bg-slate-950 border border-slate-800 rounded-2xl overflow-hidden p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center space-x-2 font-mono text-sm">
                <span className="text-sky-400 font-bold">{activeZoomFrame.scene_id}</span>
                <span className="text-slate-400">• Shot #{activeZoomFrame.shot_number}</span>
              </div>
              <button
                onClick={() => setActiveZoomFrame(null)}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="w-full aspect-video bg-black rounded-lg overflow-hidden border border-slate-800">
              <img
                src={activeZoomFrame.image_url}
                alt={activeZoomFrame.visual_description}
                className="w-full h-full object-contain"
              />
            </div>

            <div className="space-y-1.5 text-xs">
              <p className="text-slate-200 font-medium">{activeZoomFrame.visual_description}</p>
              <p className="text-slate-400 font-mono">
                Camera: <span className="text-sky-300">{activeZoomFrame.camera}</span> • Lighting:{" "}
                <span className="text-amber-300">{activeZoomFrame.lighting}</span>
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
