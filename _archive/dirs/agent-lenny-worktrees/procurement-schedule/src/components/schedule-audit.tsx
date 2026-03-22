import React, { useMemo } from "react";
import type { Estimate, ProcurementScheduleImpact } from "@/types/estimate";
import { buildProcurementScheduleAnalysis } from "@/lib/procurement/schedule-impact";

interface ScheduleAuditProps {
  estimate: Estimate;
  onUpdateEstimate: (updates: Partial<Estimate>) => void;
}

function criticalityBadge(level: ProcurementScheduleImpact["scheduleCriticality"]) {
  if (level === "critical") {
    return "bg-red-500/20 text-red-300 border-red-500/30";
  }
  if (level === "high") {
    return "bg-amber-500/20 text-amber-300 border-amber-500/30";
  }
  if (level === "medium") {
    return "bg-blue-500/20 text-blue-300 border-blue-500/30";
  }
  return "bg-emerald-500/20 text-emerald-300 border-emerald-500/30";
}

export function ScheduleAudit({ estimate, onUpdateEstimate }: ScheduleAuditProps) {
  const procurementSchedule = useMemo(
    () =>
      estimate.procurementScheduleAnalysis ||
      buildProcurementScheduleAnalysis({
        id: estimate.id,
        projectName: estimate.projectName,
        createdAt: estimate.createdAt,
        lineItems: estimate.lineItems,
        scheduleStartDate: estimate.scheduleStartDate,
        scheduleEndDate: estimate.scheduleEndDate,
        actualStartDate: estimate.actualStartDate,
        actualEndDate: estimate.actualEndDate,
      }),
    [estimate]
  );

  const longLeadItems = procurementSchedule.longLeadItems;
  const criticalCount = longLeadItems.filter((item) => item.scheduleCriticality === "critical").length;
  const highCount = longLeadItems.filter((item) => item.scheduleCriticality === "high").length;

  return (
    <div className="space-y-8 animate-in fade-in duration-300">
      <div className="bg-slate-900 border border-white/5 rounded-2xl p-8">
        <h2 className="text-2xl font-bold text-white mb-2">Project Schedule & Cadence Audit</h2>
        <p className="text-slate-400 mb-8 text-sm">
          Track planned cadence against actuals and automatically flag long-lead procurement items that can impact critical path.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="bg-slate-800/50 border border-white/5 rounded-xl p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-8 h-8 rounded-full bg-blue-500/20 text-blue-400 flex items-center justify-center font-bold">📅</div>
              <h3 className="text-lg font-semibold text-slate-200">Estimated Schedule</h3>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">Target Start Date</label>
                <input
                  type="date"
                  value={estimate.scheduleStartDate || ""}
                  onChange={(e) => onUpdateEstimate({ scheduleStartDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">Target End Date</label>
                <input
                  type="date"
                  value={estimate.scheduleEndDate || ""}
                  onChange={(e) => onUpdateEstimate({ scheduleEndDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </div>

          <div className="bg-slate-800/50 border border-white/5 rounded-xl p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-8 h-8 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold">⏱️</div>
              <h3 className="text-lg font-semibold text-slate-200">Actual Cadence</h3>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">Actual Start Date</label>
                <input
                  type="date"
                  value={estimate.actualStartDate || ""}
                  onChange={(e) => onUpdateEstimate({ actualStartDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">Actual End Date</label>
                <input
                  type="date"
                  value={estimate.actualEndDate || ""}
                  onChange={(e) => onUpdateEstimate({ actualEndDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="mt-8 pt-8 border-t border-white/10">
          <h3 className="text-sm font-bold text-slate-400 uppercase tracking-widest mb-4">Cadence Status</h3>

          <div className="flex items-center gap-4">
            {estimate.scheduleEndDate && estimate.actualEndDate ? (
              new Date(estimate.actualEndDate) <= new Date(estimate.scheduleEndDate) ? (
                <div className="px-4 py-2 rounded-lg bg-emerald-500/20 text-emerald-400 font-bold border border-emerald-500/30">
                  ✅ Completed On Schedule
                </div>
              ) : (
                <div className="px-4 py-2 rounded-lg bg-red-500/20 text-red-400 font-bold border border-red-500/30">
                  ⚠️ Delayed Completion
                </div>
              )
            ) : estimate.scheduleStartDate && estimate.actualStartDate ? (
              new Date(estimate.actualStartDate) <= new Date(estimate.scheduleStartDate) ? (
                <div className="px-4 py-2 rounded-lg bg-emerald-500/20 text-emerald-400 font-bold border border-emerald-500/30">
                  🟢 On Track (Started On Time)
                </div>
              ) : (
                <div className="px-4 py-2 rounded-lg bg-amber-500/20 text-amber-400 font-bold border border-amber-500/30">
                  🟡 Delayed Start
                </div>
              )
            ) : (
              <div className="px-4 py-2 rounded-lg bg-slate-800 text-slate-400 font-bold border border-slate-700">
                ⚪ Pending Data
              </div>
            )}

            <p className="text-sm text-slate-500">
              {estimate.actualEndDate && estimate.scheduleEndDate
                ? `Project ended ${Math.abs(Math.ceil((new Date(estimate.actualEndDate).getTime() - new Date(estimate.scheduleEndDate).getTime()) / (1000 * 60 * 60 * 24)))} days ${new Date(estimate.actualEndDate) <= new Date(estimate.scheduleEndDate) ? "early/on-time" : "late"}.`
                : "Update both estimated and actual dates to see real-time variance."}
            </p>
          </div>
        </div>
      </div>

      <div className="bg-slate-900 border border-white/5 rounded-2xl p-8">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div>
            <h3 className="text-xl font-bold text-white">Long-Lead Procurement Impact</h3>
            <p className="text-sm text-slate-400 mt-1">Rule-based release planning for equipment, materials, and supplies.</p>
          </div>
          <div className="flex gap-3 text-xs">
            <div className="px-3 py-2 rounded-lg bg-slate-800 border border-white/10 text-slate-200">
              Long-lead items: <strong>{longLeadItems.length}</strong>
            </div>
            <div className="px-3 py-2 rounded-lg bg-red-500/15 border border-red-500/30 text-red-200">
              Critical: <strong>{criticalCount}</strong>
            </div>
            <div className="px-3 py-2 rounded-lg bg-amber-500/15 border border-amber-500/30 text-amber-200">
              High risk: <strong>{highCount}</strong>
            </div>
          </div>
        </div>

        <div className="mb-4 p-4 rounded-xl bg-slate-800/60 border border-white/10">
          <p className="text-sm text-slate-200">{procurementSchedule.impactSummary}</p>
          {procurementSchedule.recommendedActions.length > 0 && (
            <ul className="mt-3 list-disc pl-5 space-y-1 text-sm text-slate-300">
              {procurementSchedule.recommendedActions.map((action) => (
                <li key={action}>{action}</li>
              ))}
            </ul>
          )}
        </div>

        {longLeadItems.length === 0 ? (
          <div className="p-4 rounded-lg bg-slate-800/40 border border-white/10 text-sm text-slate-400">
            No long-lead items detected from current line items. Add detailed equipment/material entries to unlock procurement scheduling.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-white/10">
            <table className="w-full text-sm">
              <thead className="bg-slate-800/70 text-slate-300">
                <tr>
                  <th className="text-left px-3 py-2">Item</th>
                  <th className="text-left px-3 py-2">Type</th>
                  <th className="text-left px-3 py-2">Need On Site</th>
                  <th className="text-left px-3 py-2">Release By</th>
                  <th className="text-left px-3 py-2">Approval Deadline</th>
                  <th className="text-right px-3 py-2">Float (days)</th>
                  <th className="text-left px-3 py-2">Criticality</th>
                </tr>
              </thead>
              <tbody>
                {longLeadItems.map((item) => (
                  <tr key={item.lineItemId} className="border-t border-white/5 text-slate-200 align-top">
                    <td className="px-3 py-3 min-w-[260px]">
                      <div className="font-medium">{item.description}</div>
                      <div className="text-xs text-slate-400 mt-1">Lead: {item.fabricationDurationDays + item.shippingDurationDays}d (fab {item.fabricationDurationDays}d + ship {item.shippingDurationDays}d)</div>
                    </td>
                    <td className="px-3 py-3 capitalize">{item.procurementClass}</td>
                    <td className="px-3 py-3 font-mono">{item.neededOnSiteBy}</td>
                    <td className="px-3 py-3 font-mono">{item.mustReleaseBy}</td>
                    <td className="px-3 py-3 font-mono">{item.approvalDeadline}</td>
                    <td className="px-3 py-3 text-right font-mono">{item.floatDays}</td>
                    <td className="px-3 py-3">
                      <span className={`inline-flex px-2 py-1 rounded-md border text-xs font-semibold capitalize ${criticalityBadge(item.scheduleCriticality)}`}>
                        {item.scheduleCriticality}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
