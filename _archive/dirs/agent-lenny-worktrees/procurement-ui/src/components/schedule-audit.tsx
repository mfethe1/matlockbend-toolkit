import React from "react";
import type { Estimate } from "@/types/estimate";

interface ScheduleAuditProps {
  estimate: Estimate;
  onUpdateEstimate: (updates: Partial<Estimate>) => void;
}

export function ScheduleAudit({ estimate, onUpdateEstimate }: ScheduleAuditProps) {
  return (
    <div className="space-y-8 animate-in fade-in duration-300">
      <div className="bg-slate-900 border border-white/5 rounded-2xl p-8">
        <h2 className="text-2xl font-bold text-white mb-2">Project Schedule & Cadence Audit</h2>
        <p className="text-slate-400 mb-8 text-sm">
          Track your planned construction schedule against actual progress. 
          Monitor cadence to ensure milestones are met and identify potential delays early.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Estimated Schedule */}
          <div className="bg-slate-800/50 border border-white/5 rounded-xl p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-8 h-8 rounded-full bg-blue-500/20 text-blue-400 flex items-center justify-center font-bold">
                📅
              </div>
              <h3 className="text-lg font-semibold text-slate-200">Estimated Schedule</h3>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">
                  Target Start Date
                </label>
                <input
                  type="date"
                  value={estimate.scheduleStartDate || ""}
                  onChange={(e) => onUpdateEstimate({ scheduleStartDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              
              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">
                  Target End Date
                </label>
                <input
                  type="date"
                  value={estimate.scheduleEndDate || ""}
                  onChange={(e) => onUpdateEstimate({ scheduleEndDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </div>

          {/* Actual Cadence */}
          <div className="bg-slate-800/50 border border-white/5 rounded-xl p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-8 h-8 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold">
                ⏱️
              </div>
              <h3 className="text-lg font-semibold text-slate-200">Actual Cadence</h3>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">
                  Actual Start Date
                </label>
                <input
                  type="date"
                  value={estimate.actualStartDate || ""}
                  onChange={(e) => onUpdateEstimate({ actualStartDate: e.target.value })}
                  className="w-full bg-slate-900 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              
              <div>
                <label className="block text-xs font-medium text-slate-400 uppercase tracking-widest mb-1">
                  Actual End Date
                </label>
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

        {/* Audit Status */}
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
                ? `Project ended ${Math.abs(Math.ceil((new Date(estimate.actualEndDate).getTime() - new Date(estimate.scheduleEndDate).getTime()) / (1000 * 60 * 60 * 24)))} days ${new Date(estimate.actualEndDate) <= new Date(estimate.scheduleEndDate) ? 'early/on-time' : 'late'}.`
                : "Update both estimated and actual dates to see real-time variance."}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
