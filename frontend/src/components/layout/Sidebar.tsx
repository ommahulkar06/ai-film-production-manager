"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderKanban,
  Sparkles,
  Clapperboard,
  DollarSign,
  PackageCheck,
  Sliders
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

interface SidebarProps {
  projectId?: string;
  activeTab?: string;
  onTabChange?: (tab: string) => void;
}

interface NavItem {
  label: string;
  href?: string;
  tab: string;
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/", tab: "dashboard", icon: LayoutDashboard },
  { label: "Projects", href: "/projects", tab: "projects", icon: FolderKanban },
  { label: "FilmGPT Assistant", href: "/assistant", tab: "assistant", icon: Sparkles },
  { label: "Screen Breakdown", tab: "breakdown", icon: Clapperboard },
  { label: "Budget Estimator", tab: "budget", icon: DollarSign },
  { label: "Final Production Pack", tab: "pack", icon: PackageCheck }
];

export const Sidebar: React.FC<SidebarProps> = ({
  projectId,
  activeTab,
  onTabChange
}) => {
  const pathname = usePathname();

  return (
    <aside className="w-64 shrink-0 border-r border-slate-800/80 bg-[#070a11]/95 min-h-[calc(100vh-60px)] p-4 flex flex-col justify-between">
      <div className="space-y-1">
        <div className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-400 font-mono">
          Production Workspace
        </div>

        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isGlobalLink =
            !!item.href && (item.tab === "dashboard" || item.tab === "projects" || item.tab === "assistant");
          const isActive = isGlobalLink
            ? pathname === item.href
            : activeTab === item.tab;

          if (isGlobalLink) {
            return (
              <Link
                key={item.label}
                href={item.href!}
                className={`flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                  isActive
                    ? "bg-sky-500/10 text-sky-400 border border-sky-500/30"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? "text-sky-400" : "text-slate-400"}`} />
                <span>{item.label}</span>
              </Link>
            );
          }

          if (projectId && onTabChange) {
            return (
              <button
                key={item.label}
                type="button"
                onClick={() => onTabChange(item.tab)}
                className={`w-full text-left flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                  isActive
                    ? "bg-sky-500/15 text-sky-400 border border-sky-500/30 font-semibold"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? "text-sky-400" : "text-slate-400"}`} />
                <span>{item.label}</span>
              </button>
            );
          }

          return (
            <Link
              key={item.label}
              href="/projects"
              className="flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium text-slate-500 hover:text-slate-200 hover:bg-slate-800/50 transition-colors"
              title="Open a project to use this workspace"
            >
              <Icon className="h-4 w-4 text-slate-500" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </div>

      <div className="pt-4 border-t border-slate-800/60">
        <Link
          href="/settings"
          className={`flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
            pathname === "/settings"
              ? "bg-sky-500/10 text-sky-400 border border-sky-500/30"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
          }`}
        >
          <Sliders className="h-4 w-4" />
          <span>Settings</span>
        </Link>
        <div className="mt-3 px-3 py-2 rounded-lg bg-slate-900/60 border border-slate-800/60 text-[11px] text-slate-400">
          <p className="font-semibold text-slate-300">FilmGPT</p>
          <p className="text-[10px] mt-0.5 text-slate-400">Gemini + LangChain + LangGraph</p>
        </div>
      </div>
    </aside>
  );
};
