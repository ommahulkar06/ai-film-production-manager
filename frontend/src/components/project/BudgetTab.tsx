"use client";

import React from "react";
import { DollarSign, ShieldAlert, TrendingDown, TrendingUp, HelpCircle } from "lucide-react";
import { Budget } from "@/types";

interface BudgetTabProps {
  budget: Budget | null;
}

export const BudgetTab: React.FC<BudgetTabProps> = ({ budget }) => {
  if (!budget) {
    return (
      <div className="p-12 text-center text-slate-400 border border-dashed border-slate-800 rounded-xl space-y-3">
        <DollarSign className="h-8 w-8 mx-auto text-slate-600" />
        <p className="text-sm">No budget calculated yet.</p>
        <p className="text-xs">Run the master production package to calculate deterministic cost totals.</p>
      </div>
    );
  }

  const symbol = budget.currency_symbol || "₹";

  return (
    <div className="space-y-6">
      {/* Budget Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Recommended Total */}
        <div className="p-5 rounded-xl bg-gradient-to-br from-emerald-950/40 via-slate-900 to-slate-900 border border-emerald-800/40 shadow-lg">
          <div className="flex items-center justify-between text-xs text-emerald-400 font-medium">
            <span>Recommended Budget</span>
            <DollarSign className="h-4 w-4" />
          </div>
          <p className="text-2xl font-bold text-emerald-400 mt-2 font-mono">
            {symbol}{budget.total_budget.toLocaleString("en-IN")}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">Includes 10% safety contingency</p>
        </div>

        {/* Low Tier */}
        <div className="p-5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
            <span>Low-Budget Tier</span>
            <TrendingDown className="h-4 w-4 text-sky-400" />
          </div>
          <p className="text-2xl font-bold text-slate-200 mt-2 font-mono">
            {symbol}{budget.low_budget.toLocaleString("en-IN")}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">Leaner indie crew package</p>
        </div>

        {/* High Tier */}
        <div className="p-5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
            <span>High-Budget Tier</span>
            <TrendingUp className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="text-2xl font-bold text-slate-200 mt-2 font-mono">
            {symbol}{budget.high_budget.toLocaleString("en-IN")}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">Full anamorphic studio package</p>
        </div>

        {/* Subtotal & Contingency */}
        <div className="p-5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
            <span>Contingency Buffer ({budget.contingency_percentage}%)</span>
            <ShieldAlert className="h-4 w-4 text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-amber-400 mt-2 font-mono">
            {symbol}{budget.contingency_amount.toLocaleString("en-IN")}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">
            Subtotal: {symbol}{budget.subtotal.toLocaleString("en-IN")}
          </p>
        </div>
      </div>

      {/* Line Item Table */}
      <div className="rounded-xl bg-slate-900/80 border border-slate-800 overflow-hidden shadow-lg">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h4 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
              Detailed Line-Item Breakdown
            </h4>
            <p className="text-xs text-slate-400">
              Deterministic calculations based on regional Indian market day-rates
            </p>
          </div>
          <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-800 text-sky-400 border border-slate-700">
            Currency: {budget.currency} ({symbol})
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/80 text-slate-400 font-mono text-[11px] uppercase border-b border-slate-800">
              <tr>
                <th className="p-3.5">Category</th>
                <th className="p-3.5">Item Description</th>
                <th className="p-3.5">Quantity / Unit</th>
                <th className="p-3.5">Unit Rate</th>
                <th className="p-3.5 text-right">Total Cost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {budget.items.map((it, idx) => (
                <tr key={idx} className="hover:bg-slate-800/30 transition-colors">
                  <td className="p-3.5">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-medium text-[11px]">
                      {it.category}
                    </span>
                  </td>
                  <td className="p-3.5">
                    <p className="font-semibold text-slate-200">{it.item_name}</p>
                    {it.notes && <p className="text-[11px] text-slate-400 mt-0.5">{it.notes}</p>}
                  </td>
                  <td className="p-3.5 font-mono text-slate-300">
                    {it.quantity} {it.unit}
                  </td>
                  <td className="p-3.5 font-mono text-slate-300">
                    {symbol}{it.unit_rate.toLocaleString("en-IN")}
                  </td>
                  <td className="p-3.5 font-mono font-bold text-slate-100 text-right">
                    {symbol}{it.total_cost.toLocaleString("en-IN")}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot className="bg-slate-950/90 font-mono text-xs border-t border-slate-800">
              <tr>
                <td colSpan={4} className="p-3.5 font-bold text-slate-300 text-right">
                  Subtotal:
                </td>
                <td className="p-3.5 font-bold text-slate-200 text-right">
                  {symbol}{budget.subtotal.toLocaleString("en-IN")}
                </td>
              </tr>
              <tr>
                <td colSpan={4} className="p-3.5 font-bold text-amber-400 text-right">
                  Contingency Buffer ({budget.contingency_percentage}%):
                </td>
                <td className="p-3.5 font-bold text-amber-400 text-right">
                  {symbol}{budget.contingency_amount.toLocaleString("en-IN")}
                </td>
              </tr>
              <tr className="border-t border-slate-700 bg-emerald-950/20">
                <td colSpan={4} className="p-3.5 font-extrabold text-emerald-400 text-right text-sm">
                  Final Estimated Production Budget:
                </td>
                <td className="p-3.5 font-extrabold text-emerald-400 text-right text-sm">
                  {symbol}{budget.total_budget.toLocaleString("en-IN")}
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>

      {/* Assumptions Breakdown */}
      {budget.assumptions.length > 0 && (
        <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2.5">
          <div className="flex items-center space-x-2 text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
            <HelpCircle className="h-4 w-4 text-sky-400" />
            <span>Budget Modeling Assumptions & Rules</span>
          </div>
          <ul className="space-y-1 text-xs text-slate-400 list-disc list-inside">
            {budget.assumptions.map((asm, idx) => (
              <li key={idx} className="leading-relaxed">
                {asm}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
