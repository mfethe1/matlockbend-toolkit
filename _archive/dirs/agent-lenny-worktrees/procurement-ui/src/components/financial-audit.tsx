import React, { useMemo } from "react";
import type { Estimate, LineItem } from "@/types/estimate";

interface FinancialAuditProps {
  estimate: Estimate;
  onUpdateItem: (id: string, updates: Partial<LineItem>) => void;
}

export function FinancialAudit({ estimate, onUpdateItem }: FinancialAuditProps) {
  // Compute totals
  const totalEstimatedCost = useMemo(() => {
    return estimate.lineItems.reduce((acc, item) => acc + (item.baseTotalCost || item.totalCost), 0);
  }, [estimate.lineItems]);

  const totalActualCost = useMemo(() => {
    return estimate.lineItems.reduce((acc, item) => acc + (item.actualCost || 0), 0);
  }, [estimate.lineItems]);

  const estimatedProfit = useMemo(() => {
    const markupAmt = totalEstimatedCost * (estimate.markup / 100);
    const profitAmt = totalEstimatedCost * ((estimate.profit || 0) / 100);
    return markupAmt + profitAmt;
  }, [totalEstimatedCost, estimate.markup, estimate.profit]);

  const actualProfit = useMemo(() => {
    // Total Revenue = totalEstimatedCost + markupAmt + profitAmt = estimate.total
    const revenue = estimate.total;
    // Actual Profit = Revenue - Actual Costs
    return revenue - totalActualCost;
  }, [estimate.total, totalActualCost]);

  const profitVariance = actualProfit - estimatedProfit;
  const isProfitPositive = profitVariance >= 0;

  return (
    <div className="space-y-8 animate-in fade-in duration-300">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-slate-900 border border-white/5 rounded-2xl p-6">
          <p className="text-xs font-bold text-slate-500 uppercase tracking-widest">Total Estimated Cost</p>
          <p className="text-3xl font-bold mt-2">${totalEstimatedCost.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
        </div>
        <div className="bg-slate-900 border border-white/5 rounded-2xl p-6">
          <p className="text-xs font-bold text-slate-500 uppercase tracking-widest">Total Actual Cost</p>
          <p className="text-3xl font-bold mt-2 text-blue-400">${totalActualCost.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
        </div>
        <div className="bg-slate-900 border border-white/5 rounded-2xl p-6">
          <p className="text-xs font-bold text-slate-500 uppercase tracking-widest">Estimated vs Actual Profit</p>
          <div className="mt-2 flex flex-col gap-1">
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">Estimated:</span>
              <span className="font-bold">${estimatedProfit.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">Actual:</span>
              <span className="font-bold text-green-400">${actualProfit.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
            </div>
            <div className="mt-2 pt-2 border-t border-white/10 flex justify-between items-center">
              <span className="text-xs text-slate-500 uppercase font-bold">Variance</span>
              <span className={`text-sm font-bold px-2 py-0.5 rounded ${isProfitPositive ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'}`}>
                {isProfitPositive ? "+" : ""}{profitVariance.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-slate-900 border border-white/5 rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-white/5 bg-slate-900/60">
          <h2 className="text-lg font-bold">Receipt & Invoice Tracking</h2>
          <p className="text-sm text-slate-400 mt-1">Track actual costs against your estimated line items to monitor job profitability in real-time.</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm border-collapse">
            <thead>
              <tr className="border-b border-white/5 bg-slate-900/80 text-[10px] font-bold text-slate-500 uppercase tracking-widest">
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3 text-right">Est. Cost</th>
                <th className="px-4 py-3 text-right">Actual Cost</th>
                <th className="px-4 py-3 text-right">Variance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {estimate.lineItems.map((item) => {
                const estTotal = item.baseTotalCost || item.totalCost;
                const actTotal = item.actualCost || 0;
                const variance = estTotal - actTotal;
                const isOverBudget = variance < 0;

                return (
                  <tr key={item.id} className="hover:bg-slate-800/50 transition-colors">
                    <td className="px-4 py-3 text-slate-400 text-xs">{item.category}</td>
                    <td className="px-4 py-3 font-medium text-slate-200">{item.description}</td>
                    <td className="px-4 py-3 text-right text-slate-300 font-mono">${estTotal.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex justify-end relative group">
                        <span className="absolute left-2 top-1/2 -translate-y-1/2 text-slate-500 pointer-events-none">$</span>
                        <input
                          type="number"
                          value={item.actualCost || ""}
                          onChange={(e) => {
                            const val = parseFloat(e.target.value);
                            onUpdateItem(item.id, { actualCost: isNaN(val) ? undefined : val });
                          }}
                          className="w-28 bg-slate-950 border border-white/10 rounded-lg px-2 py-1 pl-6 text-right font-mono text-blue-400 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                          placeholder="0.00"
                        />
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span className={`font-mono text-sm px-2 py-1 rounded-md ${actTotal === 0 ? 'text-slate-500' : isOverBudget ? 'bg-red-500/10 text-red-400' : 'bg-emerald-500/10 text-emerald-400'}`}>
                        {variance > 0 ? "+" : ""}{variance.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
