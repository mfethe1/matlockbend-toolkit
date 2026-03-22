"use client";

import { useState, useCallback, useEffect } from "react";

export interface MarkupConfig {
  overhead: number;
  profit: number;
  bond_insurance: number;
  contingency: number;
  mobilization: number;
  distributeEvenly: boolean;
}

interface ProfitAdjusterProps {
  subtotal: number;
  markupConfig: MarkupConfig;
  onConfigChange: (config: MarkupConfig) => void;
  onSave?: (config: MarkupConfig) => Promise<void>;
  estimateId?: string;
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

const FIELD_META: { key: keyof Omit<MarkupConfig, "distributeEvenly">; label: string; icon: string; description: string; defaultVal: number }[] = [
  { key: "overhead", label: "Overhead", icon: "🏢", description: "Office, insurance, admin costs", defaultVal: 10 },
  { key: "profit", label: "Profit", icon: "📈", description: "Company profit margin", defaultVal: 10 },
  { key: "contingency", label: "Contingency", icon: "🛡️", description: "Unforeseen conditions buffer", defaultVal: 5 },
  { key: "mobilization", label: "Mobilization", icon: "🚛", description: "Equipment & crew setup", defaultVal: 5 },
  { key: "bond_insurance", label: "Bond & Insurance", icon: "📋", description: "Performance bond & GL insurance", defaultVal: 2.5 },
];

export function ProfitAdjuster({ subtotal, markupConfig, onConfigChange, onSave, estimateId }: ProfitAdjusterProps) {
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);

  const totalMarkupPct = markupConfig.overhead + markupConfig.profit + markupConfig.contingency + markupConfig.mobilization + markupConfig.bond_insurance;
  const markupAmount = Math.round(subtotal * (totalMarkupPct / 100));
  const sellPrice = subtotal + markupAmount;

  const handleFieldChange = useCallback((field: keyof Omit<MarkupConfig, "distributeEvenly">, value: number) => {
    const clamped = Math.max(0, Math.min(100, value));
    onConfigChange({ ...markupConfig, [field]: clamped });
    setSaved(false);
  }, [markupConfig, onConfigChange]);

  const handleSave = useCallback(async () => {
    if (!onSave) return;
    setSaving(true);
    try {
      await onSave(markupConfig);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } finally {
      setSaving(false);
    }
  }, [markupConfig, onSave]);

  const handleReset = useCallback(() => {
    onConfigChange({
      overhead: 10,
      profit: 10,
      contingency: 5,
      mobilization: 5,
      bond_insurance: 2.5,
      distributeEvenly: false,
    });
    setSaved(false);
  }, [onConfigChange]);

  return (
    <div className="bg-slate-900/60 border border-white/10 rounded-2xl overflow-hidden">
      {/* Header — always visible */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between p-5 hover:bg-white/5 transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className="text-2xl">💰</span>
          <div className="text-left">
            <h3 className="text-base font-bold text-white">Profit & Markup</h3>
            <p className="text-xs text-slate-400">
              {totalMarkupPct.toFixed(1)}% total markup · {formatCurrency(markupAmount)} on {formatCurrency(subtotal)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xl font-bold text-emerald-400">{formatCurrency(sellPrice)}</span>
          <span className={`text-slate-400 text-sm transition-transform ${isExpanded ? "rotate-180" : ""}`}>▼</span>
        </div>
      </button>

      {/* Expanded panel */}
      {isExpanded && (
        <div className="border-t border-white/5 p-5 space-y-5">
          {/* Sliders */}
          {FIELD_META.map(({ key, label, icon, description }) => {
            const value = markupConfig[key];
            const amount = Math.round(subtotal * (value / 100));
            return (
              <div key={key} className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-sm">{icon}</span>
                    <span className="text-sm font-medium text-slate-200">{label}</span>
                    <span className="text-xs text-slate-500">{description}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-slate-300 tabular-nums w-[60px] text-right">
                      {formatCurrency(amount)}
                    </span>
                    <div className="flex items-center bg-slate-800 rounded-lg px-1">
                      <input
                        type="number"
                        value={value}
                        onChange={(e) => handleFieldChange(key, parseFloat(e.target.value) || 0)}
                        step={0.5}
                        min={0}
                        max={50}
                        className="w-14 bg-transparent text-right text-sm font-semibold text-white py-1 px-1 focus:outline-none tabular-nums"
                      />
                      <span className="text-xs text-slate-400 pr-1">%</span>
                    </div>
                  </div>
                </div>
                <input
                  type="range"
                  value={value}
                  onChange={(e) => handleFieldChange(key, parseFloat(e.target.value))}
                  min={0}
                  max={30}
                  step={0.5}
                  className="w-full h-1.5 bg-slate-700 rounded-full appearance-none cursor-pointer accent-blue-500"
                />
              </div>
            );
          })}

          {/* Distribute evenly toggle */}
          <div className="flex items-center justify-between pt-2 border-t border-white/5">
            <div className="flex items-center gap-2">
              <span className="text-sm">📊</span>
              <span className="text-sm text-slate-300">Distribute into line items</span>
              <span className="text-xs text-slate-500">(hides markup breakdown)</span>
            </div>
            <button
              onClick={() => onConfigChange({ ...markupConfig, distributeEvenly: !markupConfig.distributeEvenly })}
              className={`w-10 h-5 rounded-full transition-colors relative ${
                markupConfig.distributeEvenly ? "bg-blue-600" : "bg-slate-600"
              }`}
            >
              <span
                className={`absolute top-0.5 w-4 h-4 bg-white rounded-full transition-transform ${
                  markupConfig.distributeEvenly ? "translate-x-5" : "translate-x-0.5"
                }`}
              />
            </button>
          </div>

          {/* Summary bar */}
          <div className="bg-slate-800/50 rounded-xl p-4 space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-slate-400">Direct Cost</span>
              <span className="text-slate-200 tabular-nums">{formatCurrency(subtotal)}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-slate-400">Total Markup ({totalMarkupPct.toFixed(1)}%)</span>
              <span className="text-slate-200 tabular-nums">{formatCurrency(markupAmount)}</span>
            </div>
            <div className="border-t border-slate-700 pt-2 flex justify-between">
              <span className="text-base font-bold text-white">Sell Price</span>
              <span className="text-xl font-bold text-emerald-400 tabular-nums">{formatCurrency(sellPrice)}</span>
            </div>
            <div className="flex justify-between text-xs text-slate-500">
              <span>Per-lot (80 lots)</span>
              <span>{formatCurrency(Math.round(sellPrice / 80))}/lot</span>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-3 pt-1">
            {onSave && (
              <button
                onClick={handleSave}
                disabled={saving || saved}
                className={`flex-1 py-2.5 rounded-xl text-sm font-semibold transition-all ${
                  saved
                    ? "bg-emerald-600/30 text-emerald-400 border border-emerald-500/30"
                    : saving
                    ? "bg-blue-600/30 text-blue-300 cursor-wait"
                    : "bg-blue-600 text-white hover:bg-blue-700"
                }`}
              >
                {saved ? "✓ Saved" : saving ? "Saving..." : "Save Markup"}
              </button>
            )}
            <button
              onClick={handleReset}
              className="px-4 py-2.5 rounded-xl text-sm font-medium text-slate-400 hover:text-white hover:bg-slate-700 transition-colors border border-slate-700"
            >
              Reset
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
