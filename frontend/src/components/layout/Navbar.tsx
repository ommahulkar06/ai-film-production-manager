"use client";

import React from "react";
import Link from "next/link";
import { Film, Sparkles, PlusCircle, Settings, MessageSquare } from "lucide-react";

interface NavbarProps {
  currentProjectTitle?: string;
  isDemoMode?: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentProjectTitle = "The Last Letter",
  isDemoMode = true
}) => {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-800 bg-[#070a11]/90 backdrop-blur-md px-6 py-3.5 flex items-center justify-between">
      {/* Brand & Project Indicator */}
      <div className="flex items-center space-x-5">
        <Link href="/" className="flex items-center space-x-2.5 group">
          <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-white shadow-lg shadow-sky-500/20 group-hover:scale-105 transition-transform">
            <Film className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-bold tracking-tight text-white text-base">FilmGPT</span>
              <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-sky-950/80 text-sky-400 border border-sky-800">
                AI Studio
              </span>
            </div>
            <p className="text-[11px] text-slate-400 hidden sm:block">AI Film Production Manager</p>
          </div>
        </Link>

        {currentProjectTitle && (
          <div className="hidden md:flex items-center space-x-2 pl-4 border-l border-slate-800">
            <span className="text-xs text-slate-400 uppercase tracking-wider font-mono">Active Project:</span>
            <span className="text-xs font-semibold text-sky-300 bg-sky-950/50 px-2.5 py-1 rounded-md border border-sky-900/60">
              {currentProjectTitle}
            </span>
          </div>
        )}
      </div>

      {/* Right Controls & Demo Badge */}
      <div className="flex items-center space-x-3">
        {isDemoMode && (
          <div className="flex items-center space-x-1.5 bg-amber-950/40 border border-amber-800/60 px-2.5 py-1 rounded-full text-amber-400 text-xs font-medium">
            <Sparkles className="h-3.5 w-3.5 animate-pulse" />
            <span>Demo Mode Active</span>
          </div>
        )}

        <Link
          href="/assistant"
          className="flex items-center space-x-1.5 text-slate-300 hover:text-white text-xs font-medium px-2.5 py-1.5 rounded-lg border border-slate-800 hover:border-sky-800/70 hover:bg-slate-900 transition-colors"
          title="Open FilmGPT Assistant"
        >
          <MessageSquare className="h-3.5 w-3.5 text-sky-400" />
          <span className="hidden sm:inline">Assistant</span>
        </Link>

        <Link
          href="/projects/new"
          className="flex items-center space-x-1.5 bg-sky-500 hover:bg-sky-400 text-slate-950 text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors shadow-md shadow-sky-500/20"
        >
          <PlusCircle className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">New Project</span>
        </Link>

        <Link
          href="/settings"
          className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800/60 transition-colors"
          title="System Settings"
        >
          <Settings className="h-4 w-4" />
        </Link>
      </div>
    </header>
  );
};
