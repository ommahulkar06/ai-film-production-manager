"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  Calculator,
  CheckCircle2,
  DollarSign,
  Download,
  HelpCircle,
  Lightbulb,
  Loader2,
  Plus,
  ShieldAlert,
  Sparkles,
  Trash2,
  TrendingDown,
  TrendingUp
} from "lucide-react";
import { Budget, BudgetCalculateInput, BudgetSuggestion } from "@/types";
import { api } from "@/lib/api";

interface BudgetTabProps {
  projectId: string;
  budget: Budget | null;
  loading?: boolean;
  onBudgetChanged: (budget: Budget) => void;
  onDataChanged: () => Promise<void> | void;
}

function optionalInt(value: string): number | undefined {
  if (!value.trim()) return undefined;
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) ? parsed : undefined;
}

function money(symbol: string, value: number): string {
  return `${symbol}${value.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

export const BudgetTab: React.FC<BudgetTabProps> = ({
  projectId,
  budget,
  loading = false,
  onBudgetChanged,
  onDataChanged
}) => {
  const [shootingDays, setShootingDays] = useState("");
  const [leadActors, setLeadActors] = useState("");
  const [supportingActors, setSupportingActors] = useState("");
  const [locations, setLocations] = useState("");
  const [crew, setCrew] = useState("");
  const [contingency, setContingency] = useState("10");
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [itemCategory, setItemCategory] = useState("Custom");
  const [itemName, setItemName] = useState("");
  const [itemQuantity, setItemQuantity] = useState("1");
  const [itemUnit, setItemUnit] = useState("days");
  const [itemRate, setItemRate] = useState("");
  const [addingItem, setAddingItem] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [loadingSuggestions, setLoadingSuggestions] = useState(false);
  const [suggestions, setSuggestions] = useState<BudgetSuggestion[] | null>(null);
  const [suggestionMeta, setSuggestionMeta] = useState<{ model: string; provider: string; demo: boolean } | null>(null);

  const symbol = budget?.currency_symbol || "₹";
  const inputClasses =
    "w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-200 focus:border-sky-500 focus:outline-none";

  const handleCalculate = async (event: React.FormEvent) => {
    event.preventDefault();
    setCalculating(true);
    setError(null);
    setNotice(null);
    setSuggestions(null);
    try {
      const payload: BudgetCalculateInput = {
        contingency_percentage: Number.isFinite(Number(contingency)) ? Number(contingency) : 10
      };
      const parsedShooting = optionalInt(shootingDays);
      const parsedLead = optionalInt(leadActors);
      const parsedSupporting = optionalInt(supportingActors);
      const parsedLocations = optionalInt(locations);
      const parsedCrew = optionalInt(crew);
      if (parsedShooting !== undefined) payload.shooting_days = parsedShooting;
      if (parsedLead !== undefined) payload.lead_actors_count = parsedLead;
      if (parsedSupporting !== undefined) payload.supporting_actors_count = parsedSupporting;
      if (parsedLocations !== undefined) payload.locations_count = parsedLocations;
      if (parsedCrew !== undefined) payload.crew_headcount = parsedCrew;

      const result = await api.calculateBudget(projectId, payload);
      onBudgetChanged(result);
      setNotice("Budget recalculated and saved. Custom expenses from the previous plan were replaced.");
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not calculate the budget.");
    } finally {
      setCalculating(false);
    }
  };

  const handleAddItem = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!itemName.trim() || !itemRate.trim()) {
      setError("Enter an expense name and unit rate.");
      return;
    }
    const quantity = Number(itemQuantity);
    const rate = Number(itemRate);
    if (!Number.isFinite(quantity) || quantity < 0 || !Number.isFinite(rate) || rate < 0) {
      setError("Quantity and unit rate must be valid non-negative numbers.");
      return;
    }
    setAddingItem(true);
    setError(null);
    setNotice(null);
    try {
      const result = await api.addBudgetItem(projectId, {
        category: itemCategory.trim() || "Custom",
        item_name: itemName.trim(),
        quantity,
        unit: itemUnit.trim() || "fixed",
        unit_rate: rate
      });
      onBudgetChanged(result);
      setItemName("");
      setItemQuantity("1");
      setItemRate("");
      setNotice("Confirmed expense added and totals recalculated.");
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add the expense.");
    } finally {
      setAddingItem(false);
    }
  };

  const handleDeleteItem = async (itemId?: string) => {
    if (!itemId) return;
    if (!confirm("Remove this line item and recalculate the confirmed totals?")) return;
    setDeletingId(itemId);
    setError(null);
    setNotice(null);
    try {
      const result = await api.deleteBudgetItem(projectId, itemId);
      onBudgetChanged(result);
      setNotice("Line item removed and totals recalculated.");
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the line item.");
    } finally {
      setDeletingId(null);
    }
  };

  const handleSuggestions = async () => {
    setLoadingSuggestions(true);
    setError(null);
    try {
      const result = await api.getBudgetSuggestions(projectId);
      setSuggestions(result.suggestions);
      setSuggestionMeta({ model: result.model_used, provider: result.provider, demo: result.demo_mode });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load AI suggestions.");
    } finally {
      setLoadingSuggestions(false);
    }
  };

  if (loading && !budget) {
    return (
      <div className="space-y-4">
        <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="h-4 w-44 animate-pulse rounded bg-slate-800" />
          <div className="h-3 w-80 animate-pulse rounded bg-slate-800/60" />
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2, 3, 4, 5].map((index) => (
            <div key={index} className="h-20 animate-pulse rounded-xl border border-slate-800 bg-slate-900/50" />
          ))}
        </div>
        <div className="h-48 animate-pulse rounded-xl border border-slate-800 bg-slate-900/50" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <h1 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-white">
          <DollarSign className="h-4 w-4 text-emerald-400" />
          Budget Estimator
        </h1>
        <p className="text-xs text-slate-400">
          All totals are deterministic INR arithmetic. AI suggestions are advisory and never added to confirmed costs.
        </p>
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

      <form onSubmit={handleCalculate} className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div>
          <h2 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-white">
            <Calculator className="h-3.5 w-3.5 text-sky-400" />
            Calculate or recalculate
          </h2>
          <p className="text-[11px] text-slate-400">
            Leave a field blank to derive it from saved scenes, characters, and locations.
          </p>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <label className="space-y-1 text-[11px] text-slate-400">
            <span>Shooting days</span>
            <input
              type="number"
              min={1}
              value={shootingDays}
              onChange={(event) => setShootingDays(event.target.value)}
              placeholder="Derived from scenes"
              className={inputClasses}
            />
          </label>
          <label className="space-y-1 text-[11px] text-slate-400">
            <span>Lead actors</span>
            <input
              type="number"
              min={1}
              value={leadActors}
              onChange={(event) => setLeadActors(event.target.value)}
              placeholder="Derived from breakdown"
              className={inputClasses}
            />
          </label>
          <label className="space-y-1 text-[11px] text-slate-400">
            <span>Supporting actors</span>
            <input
              type="number"
              min={0}
              value={supportingActors}
              onChange={(event) => setSupportingActors(event.target.value)}
              placeholder="Derived from breakdown"
              className={inputClasses}
            />
          </label>
          <label className="space-y-1 text-[11px] text-slate-400">
            <span>Locations</span>
            <input
              type="number"
              min={1}
              value={locations}
              onChange={(event) => setLocations(event.target.value)}
              placeholder="Derived from breakdown"
              className={inputClasses}
            />
          </label>
          <label className="space-y-1 text-[11px] text-slate-400">
            <span>Crew headcount</span>
            <input
              type="number"
              min={1}
              value={crew}
              onChange={(event) => setCrew(event.target.value)}
              placeholder="14"
              className={inputClasses}
            />
          </label>
          <label className="space-y-1 text-[11px] text-slate-400">
            <span>Contingency %</span>
            <input
              type="number"
              min={0}
              max={100}
              step={0.5}
              value={contingency}
              onChange={(event) => setContingency(event.target.value)}
              className={inputClasses}
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-[11px] text-slate-500">
            Recalculation replaces the previous budget plan and its custom expenses.
          </p>
          <button
            type="submit"
            disabled={calculating}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
          >
            {calculating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Calculator className="h-3.5 w-3.5" />}
            <span>{calculating ? "Calculating…" : budget ? "Recalculate budget" : "Calculate budget"}</span>
          </button>
        </div>
      </form>

      {!budget ? (
        <div className="rounded-xl border border-dashed border-slate-800 p-12 text-center text-slate-400">
          <DollarSign className="mx-auto mb-2 h-8 w-8 text-slate-600" />
          <p className="text-sm">No budget saved yet.</p>
          <p className="text-xs">Calculate a budget to persist deterministic line items and totals.</p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-emerald-800/40 bg-gradient-to-br from-emerald-950/40 via-slate-900 to-slate-900 p-5">
              <div className="flex items-center justify-between text-xs font-medium text-emerald-400">
                <span>Confirmed total</span>
                <DollarSign className="h-4 w-4" />
              </div>
              <p className="mt-2 font-mono text-2xl font-bold text-emerald-400">
                {money(symbol, budget.total_budget)}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">
                Includes {budget.contingency_percentage}% contingency
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
              <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                <span>Low tier</span>
                <TrendingDown className="h-4 w-4 text-sky-400" />
              </div>
              <p className="mt-2 font-mono text-2xl font-bold text-slate-200">
                {money(symbol, budget.low_budget)}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Leaner package estimate</p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
              <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                <span>High tier</span>
                <TrendingUp className="h-4 w-4 text-indigo-400" />
              </div>
              <p className="mt-2 font-mono text-2xl font-bold text-slate-200">
                {money(symbol, budget.high_budget)}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Full package estimate</p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
              <div className="flex items-center justify-between text-xs font-medium text-slate-400">
                <span>Subtotal / contingency</span>
                <ShieldAlert className="h-4 w-4 text-amber-400" />
              </div>
              <p className="mt-2 font-mono text-xl font-bold text-amber-400">
                {money(symbol, budget.subtotal)}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">
                Contingency: {money(symbol, budget.contingency_amount)}
              </p>
            </div>
          </div>

          <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/80 shadow-lg">
            <div className="flex flex-col justify-between gap-2 border-b border-slate-800 p-4 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-sm font-bold uppercase tracking-wider text-white">Confirmed line items</h2>
                <p className="text-xs text-slate-400">
                  Deterministic regional rates plus any custom expenses you added.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="rounded border border-slate-700 bg-slate-800 px-2.5 py-1 font-mono text-xs text-sky-400">
                  {budget.currency} ({symbol})
                </span>
                <a
                  href={api.getBudgetExportJsonUrl(projectId)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>JSON</span>
                </a>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 bg-slate-950/80 font-mono text-[11px] uppercase text-slate-400">
                  <tr>
                    <th className="p-3.5">Category</th>
                    <th className="p-3.5">Item</th>
                    <th className="p-3.5">Quantity / unit</th>
                    <th className="p-3.5">Unit rate</th>
                    <th className="p-3.5 text-right">Total</th>
                    <th className="p-3.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {budget.items.map((item, index) => (
                    <tr key={item.id || index} className="transition-colors hover:bg-slate-800/30">
                      <td className="p-3.5">
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-300">
                          {item.category}
                        </span>
                      </td>
                      <td className="p-3.5">
                        <p className="font-semibold text-slate-200">{item.item_name}</p>
                        {item.notes && <p className="mt-0.5 text-[11px] text-slate-400">{item.notes}</p>}
                      </td>
                      <td className="p-3.5 font-mono text-slate-300">
                        {item.quantity} {item.unit}
                      </td>
                      <td className="p-3.5 font-mono text-slate-300">{money(symbol, item.unit_rate)}</td>
                      <td className="p-3.5 text-right font-mono font-bold text-slate-100">
                        {money(symbol, item.total_cost)}
                      </td>
                      <td className="p-3.5 text-right">
                        <button
                          type="button"
                          onClick={() => handleDeleteItem(item.id)}
                          disabled={!item.id || deletingId === item.id}
                          className="rounded p-1.5 text-slate-500 hover:bg-slate-800 hover:text-red-400 disabled:opacity-40"
                          title="Delete line item"
                        >
                          {deletingId === item.id ? (
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          ) : (
                            <Trash2 className="h-3.5 w-3.5" />
                          )}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="border-t border-slate-800 bg-slate-950/90 font-mono text-xs">
                  <tr>
                    <td colSpan={4} className="p-3.5 text-right font-bold text-slate-300">
                      Subtotal
                    </td>
                    <td className="p-3.5 text-right font-bold text-slate-200">
                      {money(symbol, budget.subtotal)}
                    </td>
                    <td />
                  </tr>
                  <tr>
                    <td colSpan={4} className="p-3.5 text-right font-bold text-amber-400">
                      Contingency ({budget.contingency_percentage}%)
                    </td>
                    <td className="p-3.5 text-right font-bold text-amber-400">
                      {money(symbol, budget.contingency_amount)}
                    </td>
                    <td />
                  </tr>
                  <tr className="border-t border-slate-700 bg-emerald-950/20">
                    <td colSpan={4} className="p-3.5 text-right text-sm font-extrabold text-emerald-400">
                      Confirmed total
                    </td>
                    <td className="p-3.5 text-right text-sm font-extrabold text-emerald-400">
                      {money(symbol, budget.total_budget)}
                    </td>
                    <td />
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>

          <form onSubmit={handleAddItem} className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div>
              <h2 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-white">
                <Plus className="h-3.5 w-3.5 text-sky-400" />
                Add confirmed expense
              </h2>
              <p className="text-[11px] text-slate-400">
                Added to confirmed totals using quantity × unit rate, then contingency.
              </p>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <label className="space-y-1 text-[11px] text-slate-400">
                <span>Category</span>
                <input
                  value={itemCategory}
                  onChange={(event) => setItemCategory(event.target.value)}
                  className={inputClasses}
                />
              </label>
              <label className="space-y-1 text-[11px] text-slate-400 lg:col-span-2">
                <span>Expense name</span>
                <input
                  value={itemName}
                  onChange={(event) => setItemName(event.target.value)}
                  placeholder="Rain machine rental"
                  className={inputClasses}
                />
              </label>
              <label className="space-y-1 text-[11px] text-slate-400">
                <span>Quantity</span>
                <input
                  type="number"
                  min={0}
                  step={0.5}
                  value={itemQuantity}
                  onChange={(event) => setItemQuantity(event.target.value)}
                  className={inputClasses}
                />
              </label>
              <label className="space-y-1 text-[11px] text-slate-400">
                <span>Unit</span>
                <input
                  value={itemUnit}
                  onChange={(event) => setItemUnit(event.target.value)}
                  className={inputClasses}
                />
              </label>
              <label className="space-y-1 text-[11px] text-slate-400">
                <span>Unit rate ({symbol})</span>
                <input
                  type="number"
                  min={0}
                  step={1}
                  value={itemRate}
                  onChange={(event) => setItemRate(event.target.value)}
                  placeholder="5000"
                  className={inputClasses}
                />
              </label>
              <div className="flex items-end lg:col-span-4">
                <button
                  type="submit"
                  disabled={addingItem}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
                >
                  {addingItem ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
                  <span>{addingItem ? "Adding…" : "Add expense"}</span>
                </button>
              </div>
            </div>
          </form>

          <div className="space-y-3 rounded-xl border border-indigo-900/50 bg-indigo-950/10 p-4">
            <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
              <div>
                <h2 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-300">
                  <Lightbulb className="h-3.5 w-3.5" />
                  AI suggestions — advisory only
                </h2>
                <p className="text-[11px] text-slate-400">
                  Suggestions never change confirmed totals. Demo mode uses explicit rule-based advice.
                </p>
              </div>
              <button
                type="button"
                onClick={handleSuggestions}
                disabled={loadingSuggestions}
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-800/70 bg-indigo-950/40 px-3 py-2 text-xs font-semibold text-indigo-200 hover:bg-indigo-950/70 disabled:opacity-50"
              >
                {loadingSuggestions ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Sparkles className="h-3.5 w-3.5" />
                )}
                <span>{loadingSuggestions ? "Thinking…" : "Get suggestions"}</span>
              </button>
            </div>

            {suggestionMeta && (
              <p className="text-[10px] font-mono text-slate-500">
                {suggestionMeta.model} • {suggestionMeta.provider}
                {suggestionMeta.demo ? " • demo" : ""}
              </p>
            )}

            {suggestions && suggestions.length === 0 && (
              <p className="text-xs text-slate-400">The provider returned no suggestions.</p>
            )}

            {suggestions && suggestions.length > 0 && (
              <div className="grid gap-3 md:grid-cols-2">
                {suggestions.map((suggestion, index) => (
                  <div key={index} className="space-y-1 rounded-lg border border-indigo-900/40 bg-slate-950/50 p-3">
                    <p className="text-xs font-semibold text-indigo-200">{suggestion.title}</p>
                    <p className="text-[11px] leading-relaxed text-slate-300">{suggestion.detail}</p>
                    {suggestion.estimated_savings && (
                      <p className="text-[11px] font-semibold text-emerald-400">
                        Potential savings: {suggestion.estimated_savings}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {budget.assumptions.length > 0 && (
            <div className="space-y-2.5 rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
                <HelpCircle className="h-4 w-4 text-sky-400" />
                <span>Budget modeling assumptions</span>
              </div>
              <ul className="list-inside list-disc space-y-1 text-xs text-slate-400">
                {budget.assumptions.map((assumption, index) => (
                  <li key={index} className="leading-relaxed">
                    {assumption}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
};
