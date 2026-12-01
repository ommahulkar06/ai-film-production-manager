"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderKanban,
  FileText,
  Clapperboard,
  Camera,
  Image as ImageIcon,
  DollarSign,
  CalendarCheck,
  Languages,
  AlertOctagon,
  Award,
  PackageCheck,
  Sliders,
  Sparkles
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
  direct?: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({
  projectId,
  activeTab,
  onTabChange
}) => {
  const pathname = usePathname();

  const navItems: NavItem[] = [
    { label: "FilmGPT Assistant", href: "/assistant", tab: "assistant", icon: Sparkles, direct: true },
    { label: "Dashboard", href: "/", tab: "overview", icon: LayoutDashboard },
    { label: "Projects", href: "/projects", tab: "projects", icon: FolderKanban },
    { label: "Script Studio", tab: "script", icon: FileText },
    { label: "Scenes Breakdown", tab: "scenes", icon: Clapperboard },
    { label: "Camera Planner", tab: "camera", icon: Camera },
    { label: "Visual Storyboard", tab: "storyboard", icon: ImageIcon },
    { label: "Budget Estimator", tab: "budget", icon: DollarSign },
    { label: "Production & Cast", tab: "production", icon: CalendarCheck },
    { label: "Multilingual Studio", tab: "translations", icon: Languages },
    { label: "Continuity Checker", tab: "continuity", icon: AlertOctagon },
    { label: "AI Quality / Eval", tab: "evaluation", icon: Award },
    { label: "Final Production Pack", tab: "export", icon: PackageCheck }
  ];

  return (
    <aside className="w-64 shrink-0 border-r border-slate-800/80 bg-[#070a11]/95 min-h-[calc(100vh-60px)] p-4 flex flex-col justify-between">
      <div className="space-y-1">
        <div className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-400 font-mono">
          Production Workspace
        </div>

        {navItems.map((item) => {
          const Icon = item.icon;
          const isDirectLink = !!item.href && (item.direct || !projectId || item.tab === "projects");
          const isActive = activeTab
            ? activeTab === item.tab
            : item.href
            ? pathname === item.href
            : false;

          if (isDirectLink) {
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

          // Project tab link
          return (
            <button
              key={item.label}
              onClick={() => {
                if (onTabChange) {
                  onTabChange(item.tab);
                } else if (projectId) {
                  window.location.href = `/projects/${projectId}?tab=${item.tab}`;
                }
              }}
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
        })}
      </div>

      <div className="pt-4 border-t border-slate-800/60">
        <Link
          href="/settings"
          className="flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 transition-colors"
        >
          <Sliders className="h-4 w-4 text-slate-400" />
          <span>Settings & Models</span>
        </Link>
        <div className="mt-3 px-3 py-2 rounded-lg bg-slate-900/60 border border-slate-800/60 text-[11px] text-slate-400">
          <p className="font-semibold text-slate-300">FilmGen v1.0 Enterprise</p>
          <p className="text-[10px] mt-0.5 text-slate-400">PostgreSQL + pgvector ready</p>
        </div>
      </div>
    </aside>
  );
};
