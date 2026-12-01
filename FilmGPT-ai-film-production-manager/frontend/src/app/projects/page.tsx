"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { PlusCircle, Clapperboard, Trash2, ArrowRight, Sparkles, FolderKanban } from "lucide-react";
import { api } from "@/lib/api";
import { Project } from "@/types";

export default function ProjectsListPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchList() {
      try {
        const data = await api.getProjects();
        setProjects(data);
      } catch (e) {
        console.error("Error fetching projects:", e);
      } finally {
        setLoading(false);
      }
    }
    fetchList();
  }, []);

  const handleDelete = async (id: string, title: string) => {
    if (!confirm(`Are you sure you want to delete '${title}'?`)) return;
    try {
      await api.deleteProject(id);
      setProjects((prev) => prev.filter((p) => p.id !== id));
    } catch (e: any) {
      alert("Failed to delete project: " + e.message);
    }
  };

  return (
    <div className="min-h-screen bg-[#070a11] text-slate-100 flex flex-col">
      <Navbar />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar activeTab="projects" />

        <main className="flex-1 p-6 overflow-y-auto max-w-7xl mx-auto w-full space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between p-6 rounded-2xl bg-slate-900/80 border border-slate-800">
            <div>
              <div className="flex items-center space-x-2">
                <FolderKanban className="h-5 w-5 text-sky-400" />
                <h1 className="text-xl font-bold text-white">Production Projects Library</h1>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Manage all your film and television pre-production packages
              </p>
            </div>

            <Link
              href="/projects/new"
              className="flex items-center space-x-2 px-4 py-2.5 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs transition-colors shadow-md shadow-sky-500/20"
            >
              <PlusCircle className="h-4 w-4" />
              <span>Create New Project</span>
            </Link>
          </div>

          {/* Projects Grid */}
          {loading ? (
            <div className="py-20 text-center text-slate-400">Loading projects...</div>
          ) : projects.length === 0 ? (
            <div className="p-16 text-center text-slate-400 border border-dashed border-slate-800 rounded-2xl space-y-3">
              <Clapperboard className="h-10 w-10 mx-auto text-slate-600" />
              <p className="text-sm font-semibold">No film projects found</p>
              <p className="text-xs">Create your first film project to start generating production packages.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {projects.map((proj) => (
                <div
                  key={proj.id}
                  className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800 hover:border-sky-500/40 transition-all shadow-lg flex flex-col justify-between space-y-4 group"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] uppercase font-mono font-bold px-2 py-0.5 rounded bg-sky-500/15 text-sky-300 border border-sky-500/30">
                        {proj.production_type}
                      </span>
                      <span className="text-[11px] text-slate-400">{proj.production_scale}</span>
                    </div>

                    <h3 className="text-base font-bold text-white group-hover:text-sky-300 transition-colors">
                      {proj.title}
                    </h3>
                    <p className="text-xs text-slate-400 line-clamp-2">
                      {proj.genre} • {proj.target_duration} mins runtime • {proj.country_region}
                    </p>
                  </div>

                  <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-emerald-400 font-bold">
                        {proj.production_readiness.toFixed(0)}% Ready
                      </span>
                    </div>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => handleDelete(proj.id, proj.title)}
                        className="p-1.5 text-slate-500 hover:text-red-400 rounded hover:bg-slate-800"
                        title="Delete project"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>

                      <Link
                        href={`/projects/${proj.id}`}
                        className="flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-sky-500 hover:text-slate-950 font-semibold text-xs transition-colors"
                      >
                        <span>Open</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
