"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clapperboard,
  Clock,
  FileText,
  Filter,
  Loader2,
  MapPin,
  Package,
  Pencil,
  Play,
  Save,
  Search,
  Shirt,
  Sun,
  Trash2,
  Upload,
  Users,
  Volume2,
  X
} from "lucide-react";
import { Script, Scene, SceneUpdate } from "@/types";
import { api } from "@/lib/api";

interface ScenesTabProps {
  projectId: string;
  script: Script | null;
  scenes: Scene[];
  loading?: boolean;
  onScriptChanged: (script: Script) => void;
  onScenesChanged: (scenes: Scene[]) => void;
  onDataChanged: () => Promise<void> | void;
}

type EditDraft = {
  heading: string;
  int_ext: string;
  location_name: string;
  time_of_day: string;
  duration_estimate: string;
  difficulty: string;
  action_description: string;
  dialogue_summary: string;
  lighting_needs: string;
  sound_needs: string;
  special_equipment: string;
  continuity_requirements: string;
  weather: string;
  characters: string;
  props: string;
  wardrobe: string;
  extras: string;
  vehicles: string;
};

function splitList(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function toDraft(scene: Scene): EditDraft {
  return {
    heading: scene.heading,
    int_ext: scene.int_ext,
    location_name: scene.location_name,
    time_of_day: scene.time_of_day,
    duration_estimate: scene.duration_estimate,
    difficulty: scene.difficulty,
    action_description: scene.action_description || "",
    dialogue_summary: scene.dialogue_summary || "",
    lighting_needs: scene.lighting_needs || "",
    sound_needs: scene.sound_needs || "",
    special_equipment: scene.special_equipment || "",
    continuity_requirements: scene.continuity_requirements || "",
    weather: scene.weather || "",
    characters: (scene.characters || []).join(", "),
    props: (scene.props || []).join(", "),
    wardrobe: (scene.wardrobe || []).join(", "),
    extras: (scene.extras || []).join(", "),
    vehicles: (scene.vehicles || []).join(", ")
  };
}

function toUpdate(draft: EditDraft): SceneUpdate {
  return {
    heading: draft.heading.trim(),
    int_ext: draft.int_ext,
    location_name: draft.location_name.trim(),
    time_of_day: draft.time_of_day.trim(),
    duration_estimate: draft.duration_estimate.trim(),
    difficulty: draft.difficulty,
    action_description: draft.action_description,
    dialogue_summary: draft.dialogue_summary,
    lighting_needs: draft.lighting_needs,
    sound_needs: draft.sound_needs,
    special_equipment: draft.special_equipment,
    continuity_requirements: draft.continuity_requirements,
    weather: draft.weather,
    characters: splitList(draft.characters),
    props: splitList(draft.props),
    wardrobe: splitList(draft.wardrobe),
    extras: splitList(draft.extras),
    vehicles: splitList(draft.vehicles)
  };
}

export const ScenesTab: React.FC<ScenesTabProps> = ({
  projectId,
  script,
  scenes,
  loading = false,
  onScriptChanged,
  onScenesChanged,
  onDataChanged
}) => {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedDifficulty, setSelectedDifficulty] = useState("ALL");
  const [scriptDraft, setScriptDraft] = useState(script?.raw_content ?? "");
  const [showScriptEditor, setShowScriptEditor] = useState(!script);
  const [savingScript, setSavingScript] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [modelInfo, setModelInfo] = useState<{
    model: string;
    provider: string;
    demo: boolean;
    usedFallback: boolean;
  } | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState<EditDraft | null>(null);
  const [savingScene, setSavingScene] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    setScriptDraft(script?.raw_content ?? "");
    setShowScriptEditor(!script);
  }, [script?.id]);

  const filteredScenes = scenes.filter((scene) => {
    const query = searchQuery.toLowerCase();
    const matchesSearch =
      scene.heading.toLowerCase().includes(query) ||
      scene.location_name.toLowerCase().includes(query) ||
      (scene.characters || []).some((character) => character.toLowerCase().includes(query));
    const matchesDifficulty =
      selectedDifficulty === "ALL" || scene.difficulty.toUpperCase() === selectedDifficulty;
    return matchesSearch && matchesDifficulty;
  });

  const handleSaveScript = async () => {
    if (!scriptDraft.trim()) {
      setError("Screenplay text cannot be empty.");
      return;
    }
    setSavingScript(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await api.submitScriptText(projectId, scriptDraft, "text");
      onScriptChanged(saved);
      setShowScriptEditor(false);
      setNotice("Screenplay saved. Run the breakdown to refresh scenes.");
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the screenplay.");
    } finally {
      setSavingScript(false);
    }
  };

  const handleUpload = async (file: File | null) => {
    if (!file) return;
    setUploading(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await api.uploadScriptFile(projectId, file);
      onScriptChanged(saved);
      setShowScriptEditor(false);
      setNotice(`Uploaded ${saved.file_name || file.name}. Run the breakdown to refresh scenes.`);
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not upload the screenplay.");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleRun = async () => {
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      const result = await api.runBreakdown(projectId);
      onScenesChanged(result.scenes);
      setModelInfo({
        model: result.model_used,
        provider: result.provider,
        demo: result.demo_mode,
        usedFallback: Boolean(result.used_fallback)
      });
      setNotice(
        `Breakdown saved: ${result.scene_count} scenes, ${result.character_count} characters, ${result.location_count} locations.`
      );
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Screen breakdown failed.");
    } finally {
      setRunning(false);
    }
  };

  const startEdit = (scene: Scene) => {
    setEditingId(scene.id);
    setEditDraft(toDraft(scene));
    setError(null);
    setNotice(null);
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditDraft(null);
  };

  const handleSaveScene = async (sceneId: string) => {
    if (!editDraft) return;
    setSavingScene(true);
    setError(null);
    try {
      const updated = await api.updateScene(projectId, sceneId, toUpdate(editDraft));
      onScenesChanged(scenes.map((scene) => (scene.id === sceneId ? updated : scene)));
      setNotice(`Scene ${updated.scene_id} updated.`);
      cancelEdit();
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update the scene.");
    } finally {
      setSavingScene(false);
    }
  };

  const handleDeleteScene = async (scene: Scene) => {
    if (!confirm(`Delete scene ${scene.scene_id} — ${scene.heading}? This cannot be undone.`)) return;
    setError(null);
    try {
      await api.deleteScene(projectId, scene.id);
      onScenesChanged(scenes.filter((item) => item.id !== scene.id));
      setNotice(`Scene ${scene.scene_id} deleted.`);
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the scene.");
    }
  };

  const inputClasses =
    "w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-200 focus:border-sky-500 focus:outline-none";

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-white">
            <Clapperboard className="h-4 w-4 text-sky-400" />
            Screen Breakdown
          </h1>
          <p className="text-xs text-slate-400">
            Gemini + LangChain structured output, validated and persisted. Demo mode is labelled.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {script && (
            <button
              type="button"
              onClick={() => setShowScriptEditor((value) => !value)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
            >
              <FileText className="h-3.5 w-3.5" />
              <span>{showScriptEditor ? "Hide screenplay" : "Edit screenplay"}</span>
            </button>
          )}
          <button
            type="button"
            onClick={handleRun}
            disabled={loading || !script || !script.raw_content.trim() || running}
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {running ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
            <span>{running ? "Analyzing…" : "Run breakdown"}</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-900/60 bg-rose-950/30 p-3 text-xs text-rose-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-start gap-2 rounded-xl border border-emerald-900/60 bg-emerald-950/20 p-3 text-xs text-emerald-200">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {loading && !script && (
        <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="h-3.5 w-40 animate-pulse rounded bg-slate-800" />
          <div className="h-24 w-full animate-pulse rounded-lg bg-slate-800/60" />
        </div>
      )}

      {(showScriptEditor || !script) && !loading && (
        <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-xs font-bold uppercase tracking-wider text-white">Screenplay input</h2>
              <p className="text-[11px] text-slate-400">
                Paste a screenplay or upload a text, PDF, DOCX, or audio file.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".txt,.md,.fountain,.pdf,.docx,.doc,.mp3,.wav,.m4a,.ogg,.webm"
                onChange={(event) => handleUpload(event.target.files?.[0] || null)}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 disabled:opacity-50"
              >
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
                <span>{uploading ? "Uploading…" : "Upload file"}</span>
              </button>
            </div>
          </div>

          <textarea
            value={scriptDraft}
            onChange={(event) => setScriptDraft(event.target.value)}
            rows={10}
            placeholder="INT. LOCATION - NIGHT&#10;&#10;Action and dialogue…"
            className="w-full rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-xs leading-relaxed text-slate-200 focus:border-sky-500 focus:outline-none"
          />

          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-[11px] text-slate-500">
              {script
                ? `Current file: ${script.file_name || "pasted text"} • language: ${script.detected_language}`
                : "No screenplay saved for this project yet."}
            </p>
            <button
              type="button"
              onClick={handleSaveScript}
              disabled={savingScript || !scriptDraft.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {savingScript ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
              <span>{savingScript ? "Saving…" : "Save screenplay"}</span>
            </button>
          </div>
        </div>
      )}

      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-sm font-bold text-white">
            Scene breakdown ({scenes.length} scene{scenes.length === 1 ? "" : "s"})
          </h2>
          <p className="text-[11px] text-slate-400">
            {modelInfo
              ? `Generated with ${modelInfo.model} (${modelInfo.provider}${
                  modelInfo.demo ? ", demo" : ""
                }${modelInfo.usedFallback ? ", fallback used" : ""})`
              : loading
              ? "Loading the saved screenplay and scenes…"
              : script
              ? "Run the breakdown to generate or refresh scenes."
              : "Save a screenplay first."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder="Search scene, location, character…"
              className="w-64 rounded-lg border border-slate-800 bg-slate-950 py-2 pl-9 pr-3 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
            />
          </div>
          <div className="relative">
            <Filter className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <select
              value={selectedDifficulty}
              onChange={(event) => setSelectedDifficulty(event.target.value)}
              className="rounded-lg border border-slate-800 bg-slate-950 py-2 pl-9 pr-3 text-xs text-slate-300 focus:border-sky-500 focus:outline-none"
            >
              <option value="ALL">All difficulties</option>
              <option value="LOW">Low</option>
              <option value="MEDIUM">Medium</option>
              <option value="HIGH">High</option>
            </select>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {loading && scenes.length === 0 ? (
          <>
            {[0, 1].map((index) => (
              <div key={index} className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <div className="h-4 w-48 animate-pulse rounded bg-slate-800" />
                <div className="h-3 w-full animate-pulse rounded bg-slate-800/60" />
                <div className="h-16 w-full animate-pulse rounded bg-slate-800/40" />
              </div>
            ))}
          </>
        ) : scenes.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 p-12 text-center text-slate-400">
            <Clapperboard className="mx-auto mb-2 h-8 w-8 text-slate-600" />
            <p className="text-sm">No scenes saved yet.</p>
            <p className="text-xs">Save a screenplay, then run the breakdown to persist scenes.</p>
          </div>
        ) : filteredScenes.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 p-10 text-center text-xs text-slate-400">
            No scenes match the current filter.
          </div>
        ) : (
          filteredScenes.map((scene) => {
            const isEditing = editingId === scene.id && editDraft;
            const difficulty = scene.difficulty.toLowerCase();

            return (
              <div
                key={scene.id}
                className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/80 p-5 transition-all hover:border-slate-700"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <span className="rounded border border-sky-500/30 bg-sky-500/10 px-2 py-1 font-mono text-xs font-bold text-sky-400">
                      {scene.scene_id}
                    </span>
                    <h3 className="truncate font-mono text-sm font-bold text-white">{scene.heading}</h3>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="flex items-center gap-1 text-xs text-slate-400">
                      <Clock className="h-3.5 w-3.5" />
                      {scene.duration_estimate}
                    </span>
                    <span
                      className={`rounded border px-2 py-0.5 text-[11px] font-semibold uppercase ${
                        difficulty === "high"
                          ? "border-red-800/60 bg-red-950/40 text-red-400"
                          : difficulty === "medium"
                          ? "border-amber-800/60 bg-amber-950/40 text-amber-400"
                          : "border-emerald-800/60 bg-emerald-950/40 text-emerald-400"
                      }`}
                    >
                      {scene.difficulty}
                    </span>
                    {isEditing ? (
                      <button
                        type="button"
                        onClick={cancelEdit}
                        className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                        title="Cancel edit"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() => startEdit(scene)}
                          className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-sky-300"
                          title="Edit scene"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteScene(scene)}
                          className="rounded p-1.5 text-slate-500 hover:bg-slate-800 hover:text-red-400"
                          title="Delete scene"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {isEditing && editDraft ? (
                  <div className="grid gap-3 sm:grid-cols-2">
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Heading</span>
                      <input
                        value={editDraft.heading}
                        onChange={(event) => setEditDraft({ ...editDraft, heading: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Location</span>
                      <input
                        value={editDraft.location_name}
                        onChange={(event) => setEditDraft({ ...editDraft, location_name: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>INT / EXT</span>
                      <select
                        value={editDraft.int_ext}
                        onChange={(event) => setEditDraft({ ...editDraft, int_ext: event.target.value })}
                        className={inputClasses}
                      >
                        <option value="INT">INT</option>
                        <option value="EXT">EXT</option>
                        <option value="INT/EXT">INT/EXT</option>
                      </select>
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Time of day</span>
                      <input
                        value={editDraft.time_of_day}
                        onChange={(event) => setEditDraft({ ...editDraft, time_of_day: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Duration</span>
                      <input
                        value={editDraft.duration_estimate}
                        onChange={(event) => setEditDraft({ ...editDraft, duration_estimate: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Difficulty</span>
                      <select
                        value={editDraft.difficulty}
                        onChange={(event) => setEditDraft({ ...editDraft, difficulty: event.target.value })}
                        className={inputClasses}
                      >
                        <option value="Low">Low</option>
                        <option value="Medium">Medium</option>
                        <option value="High">High</option>
                      </select>
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400 sm:col-span-2">
                      <span>Action description</span>
                      <textarea
                        value={editDraft.action_description}
                        onChange={(event) => setEditDraft({ ...editDraft, action_description: event.target.value })}
                        rows={2}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400 sm:col-span-2">
                      <span>Dialogue summary</span>
                      <textarea
                        value={editDraft.dialogue_summary}
                        onChange={(event) => setEditDraft({ ...editDraft, dialogue_summary: event.target.value })}
                        rows={2}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Characters (comma separated)</span>
                      <input
                        value={editDraft.characters}
                        onChange={(event) => setEditDraft({ ...editDraft, characters: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Props (comma separated)</span>
                      <input
                        value={editDraft.props}
                        onChange={(event) => setEditDraft({ ...editDraft, props: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Wardrobe (comma separated)</span>
                      <input
                        value={editDraft.wardrobe}
                        onChange={(event) => setEditDraft({ ...editDraft, wardrobe: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Extras (comma separated)</span>
                      <input
                        value={editDraft.extras}
                        onChange={(event) => setEditDraft({ ...editDraft, extras: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Vehicles (comma separated)</span>
                      <input
                        value={editDraft.vehicles}
                        onChange={(event) => setEditDraft({ ...editDraft, vehicles: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Weather</span>
                      <input
                        value={editDraft.weather}
                        onChange={(event) => setEditDraft({ ...editDraft, weather: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Lighting needs</span>
                      <input
                        value={editDraft.lighting_needs}
                        onChange={(event) => setEditDraft({ ...editDraft, lighting_needs: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Sound needs</span>
                      <input
                        value={editDraft.sound_needs}
                        onChange={(event) => setEditDraft({ ...editDraft, sound_needs: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400">
                      <span>Special equipment</span>
                      <input
                        value={editDraft.special_equipment}
                        onChange={(event) => setEditDraft({ ...editDraft, special_equipment: event.target.value })}
                        className={inputClasses}
                      />
                    </label>
                    <label className="space-y-1 text-[11px] text-slate-400 sm:col-span-2">
                      <span>Continuity requirements</span>
                      <textarea
                        value={editDraft.continuity_requirements}
                        onChange={(event) =>
                          setEditDraft({ ...editDraft, continuity_requirements: event.target.value })
                        }
                        rows={2}
                        className={inputClasses}
                      />
                    </label>
                    <div className="flex justify-end sm:col-span-2">
                      <button
                        type="button"
                        onClick={() => handleSaveScene(scene.id)}
                        disabled={savingScene}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
                      >
                        {savingScene ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                        <span>{savingScene ? "Saving…" : "Save scene"}</span>
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    {scene.action_description && (
                      <p className="rounded-lg border border-slate-800/40 bg-slate-950/40 p-3 text-xs italic text-slate-300">
                        “{scene.action_description}”
                      </p>
                    )}

                    <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2 md:grid-cols-3">
                      <div className="space-y-1 rounded-lg border border-slate-800/60 bg-slate-950/60 p-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                          <Users className="h-3.5 w-3.5 text-sky-400" />
                          <span>Characters</span>
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {(scene.characters || []).length > 0 ? (
                            scene.characters.map((character, index) => (
                              <span key={index} className="rounded bg-sky-950/50 px-1.5 py-0.5 text-[11px] text-sky-300">
                                {character}
                              </span>
                            ))
                          ) : (
                            <span className="text-slate-500">None listed</span>
                          )}
                        </div>
                      </div>

                      <div className="space-y-1 rounded-lg border border-slate-800/60 bg-slate-950/60 p-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                          <Package className="h-3.5 w-3.5 text-amber-400" />
                          <span>Props</span>
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {(scene.props || []).length > 0 ? (
                            scene.props.map((prop, index) => (
                              <span key={index} className="rounded bg-amber-950/40 px-1.5 py-0.5 text-[11px] text-amber-300">
                                {prop}
                              </span>
                            ))
                          ) : (
                            <span className="text-slate-500">None specified</span>
                          )}
                        </div>
                      </div>

                      <div className="space-y-1 rounded-lg border border-slate-800/60 bg-slate-950/60 p-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                          <MapPin className="h-3.5 w-3.5 text-emerald-400" />
                          <span>Location</span>
                        </div>
                        <p className="text-[11px] text-slate-300">
                          {scene.int_ext}. {scene.location_name} — {scene.time_of_day}
                        </p>
                      </div>

                      <div className="space-y-1 rounded-lg border border-slate-800/60 bg-slate-950/60 p-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                          <Sun className="h-3.5 w-3.5 text-yellow-400" />
                          <span>Lighting</span>
                        </div>
                        <p className="text-[11px] text-slate-300">{scene.lighting_needs || "Not specified"}</p>
                      </div>

                      <div className="space-y-1 rounded-lg border border-slate-800/60 bg-slate-950/60 p-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                          <Volume2 className="h-3.5 w-3.5 text-indigo-400" />
                          <span>Sound</span>
                        </div>
                        <p className="text-[11px] text-slate-300">{scene.sound_needs || "Not specified"}</p>
                      </div>

                      <div className="space-y-1 rounded-lg border border-slate-800/60 bg-slate-950/60 p-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                          <Shirt className="h-3.5 w-3.5 text-rose-400" />
                          <span>Continuity</span>
                        </div>
                        <p className="text-[11px] text-slate-300">
                          {scene.continuity_requirements || "Not specified"}
                        </p>
                      </div>
                    </div>
                  </>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
