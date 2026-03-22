"use client";

import React, { useMemo, useState } from "react";
import type { LineItem } from "@/types/estimate";
import { partitionByTrade, type TradePackage, type TradePartitionResult } from "@/lib/trade-partitioning";
import { createInviteSubsAction, type InviteActionResult } from "@/lib/trade-package-invites";

interface TradePackagesViewProps {
  lineItems: LineItem[];
  onInviteCreated?: (result: InviteActionResult) => void;
}

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(n);
}

export function TradePackagesView({ lineItems, onInviteCreated }: TradePackagesViewProps) {
  const [expandedPkg, setExpandedPkg] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");

  const result = useMemo(() => partitionByTrade(lineItems), [lineItems]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            📦 Trade Bid Packages
          </h3>
          <p className="text-xs text-slate-400 mt-1">
            {result.packageCount} packages · {fmt(result.totalValue)} total ·{" "}
            {result.unclassified.length > 0 && (
              <span className="text-amber-400">
                {result.unclassified.length} items unclassified
              </span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setViewMode("grid")}
            className={`px-3 py-1 text-xs rounded-lg transition-all ${
              viewMode === "grid"
                ? "bg-blue-600 text-white"
                : "bg-slate-800 text-slate-400 hover:text-white"
            }`}
          >
            Grid
          </button>
          <button
            onClick={() => setViewMode("list")}
            className={`px-3 py-1 text-xs rounded-lg transition-all ${
              viewMode === "list"
                ? "bg-blue-600 text-white"
                : "bg-slate-800 text-slate-400 hover:text-white"
            }`}
          >
            List
          </button>
        </div>
      </div>

      {/* Stacked cost bar */}
      <div className="bg-slate-900 border border-white/5 rounded-xl p-4">
        <p className="text-[10px] text-slate-500 uppercase tracking-wider font-bold mb-3">
          Cost Distribution by Trade
        </p>
        <div className="flex h-8 rounded-lg overflow-hidden gap-0.5">
          {result.packages.map((pkg) => {
            const pct = (pkg.subtotal / result.totalValue) * 100;
            if (pct < 1) return null;
            return (
              <div
                key={pkg.divisionCode}
                className="relative group cursor-pointer transition-all hover:opacity-90"
                style={{
                  width: `${pct}%`,
                  backgroundColor: pkg.color,
                  minWidth: pct > 3 ? "24px" : "8px",
                }}
                onClick={() =>
                  setExpandedPkg(
                    expandedPkg === pkg.divisionCode ? null : pkg.divisionCode,
                  )
                }
              >
                {pct > 5 && (
                  <span className="absolute inset-0 flex items-center justify-center text-[10px] font-bold text-white/90 truncate px-1">
                    {pkg.icon} {Math.round(pct)}%
                  </span>
                )}
                {/* Tooltip */}
                <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:block z-10">
                  <div className="bg-slate-800 border border-white/10 rounded-lg px-3 py-2 text-xs whitespace-nowrap shadow-xl">
                    <p className="font-bold text-white">
                      {pkg.icon} {pkg.divisionName}
                    </p>
                    <p className="text-slate-400">
                      {fmt(pkg.subtotal)} · {pkg.itemCount} items ·{" "}
                      {Math.round(pct)}%
                    </p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
        <div className="flex flex-wrap gap-3 mt-3">
          {result.packages.slice(0, 8).map((pkg) => (
            <div key={pkg.divisionCode} className="flex items-center gap-1.5 text-[10px] text-slate-400">
              <div
                className="w-2.5 h-2.5 rounded-sm"
                style={{ backgroundColor: pkg.color }}
              />
              <span>
                Div {pkg.divisionCode} - {pkg.divisionName}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Package Cards */}
      {viewMode === "grid" ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {result.packages.map((pkg) => (
            <PackageCard
              key={pkg.divisionCode}
              pkg={pkg}
              totalValue={result.totalValue}
              isExpanded={expandedPkg === pkg.divisionCode}
              isSelfPerform={result.selfPerformPackages.includes(pkg.divisionCode)}
              onToggle={() =>
                setExpandedPkg(
                  expandedPkg === pkg.divisionCode ? null : pkg.divisionCode,
                )
              }
              onInviteCreated={onInviteCreated}
            />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {result.packages.map((pkg) => (
            <PackageRow
              key={pkg.divisionCode}
              pkg={pkg}
              totalValue={result.totalValue}
              isExpanded={expandedPkg === pkg.divisionCode}
              isSelfPerform={result.selfPerformPackages.includes(pkg.divisionCode)}
              onToggle={() =>
                setExpandedPkg(
                  expandedPkg === pkg.divisionCode ? null : pkg.divisionCode,
                )
              }
            />
          ))}
        </div>
      )}

      {/* Unclassified items */}
      {result.unclassified.length > 0 && (
        <div className="bg-amber-950/20 border border-amber-800/30 rounded-xl p-4">
          <h4 className="text-sm font-bold text-amber-400 mb-2">
            ⚠️ Unclassified Items ({result.unclassified.length})
          </h4>
          <p className="text-xs text-amber-300/60 mb-3">
            These items couldn&apos;t be auto-classified into a CSI division.
            Assign them manually or they&apos;ll be included in the GC scope.
          </p>
          <div className="space-y-1">
            {result.unclassified.slice(0, 5).map((item) => (
              <div
                key={item.id}
                className="flex justify-between text-xs text-amber-300/80 py-1 border-b border-amber-800/20"
              >
                <span className="truncate pr-2">{item.description}</span>
                <span className="font-mono whitespace-nowrap">
                  {fmt(item.totalCost)}
                </span>
              </div>
            ))}
            {result.unclassified.length > 5 && (
              <p className="text-xs text-amber-500 italic mt-1">
                +{result.unclassified.length - 5} more
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export function createInviteSubsClickHandler(params: {
  pkg: TradePackage;
  storage?: Storage;
  onInviteCreated?: (result: InviteActionResult) => void;
}) {
  const action = createInviteSubsAction(params.pkg, {
    storage: params.storage,
    onInviteCreated: params.onInviteCreated,
  });

  return (e: React.MouseEvent<HTMLButtonElement>) => {
    e.stopPropagation();
    return action();
  };
}

function PackageCard({
  pkg,
  totalValue,
  isExpanded,
  isSelfPerform,
  onToggle,
  onInviteCreated,
}: {
  pkg: TradePackage;
  totalValue: number;
  isExpanded: boolean;
  isSelfPerform: boolean;
  onToggle: () => void;
  onInviteCreated?: (result: InviteActionResult) => void;
}) {
  const pct = (pkg.subtotal / totalValue) * 100;
  const inviteSubs = createInviteSubsClickHandler({
    pkg,
    storage: typeof window !== "undefined" ? window.localStorage : undefined,
    onInviteCreated,
  });

  return (
    <div
      className={`bg-slate-900 border rounded-xl overflow-hidden transition-all cursor-pointer hover:border-slate-600 ${
        isExpanded ? "border-blue-500 ring-1 ring-blue-500/20" : "border-white/5"
      }`}
      onClick={onToggle}
    >
      <div className="p-4">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className="text-2xl">{pkg.icon}</span>
            <div>
              <p className="text-sm font-bold text-white">
                Div {pkg.divisionCode} — {pkg.divisionName}
              </p>
              <p className="text-[10px] text-slate-500">{pkg.tradeLabel}</p>
            </div>
          </div>
          {isSelfPerform && (
            <span className="text-[9px] px-1.5 py-0.5 bg-slate-800 text-slate-400 rounded font-medium">
              Self-perform
            </span>
          )}
        </div>

        <div className="flex items-end justify-between">
          <div>
            <p className="text-xl font-bold text-white">{fmt(pkg.subtotal)}</p>
            <p className="text-xs text-slate-500">
              {pkg.itemCount} items · {Math.round(pct)}% of total
            </p>
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-3 h-1.5 bg-slate-800 rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all"
            style={{
              width: `${Math.min(pct, 100)}%`,
              backgroundColor: pkg.color,
            }}
          />
        </div>
      </div>

      {/* Expanded line items */}
      {isExpanded && (
        <div className="border-t border-white/5 bg-slate-950/50 p-4">
          <div className="flex justify-between items-center mb-3">
            <p className="text-[10px] text-slate-500 uppercase tracking-wider font-bold">
              Line Items
            </p>
            <button
              className="px-3 py-1 bg-blue-600 hover:bg-blue-500 text-white text-[10px] font-bold rounded-lg transition-all"
              onClick={inviteSubs}
              data-testid={`invite-subs-${pkg.divisionCode}`}
            >
              📧 Invite Subs
            </button>
          </div>
          <div className="space-y-1 max-h-[200px] overflow-y-auto">
            {pkg.lineItems.map((item) => (
              <div
                key={item.id}
                className="flex justify-between text-xs text-slate-400 py-1.5 border-b border-white/3 last:border-0"
              >
                <span className="truncate pr-2 max-w-[60%]">
                  {item.description}
                </span>
                <span className="font-mono whitespace-nowrap text-slate-300">
                  {item.quantity} {item.unit} · {fmt(item.totalCost)}
                </span>
              </div>
            ))}
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <p className="text-[10px] text-slate-600">
              Typical subs:{" "}
              {pkg.typicalSubs.map((s, i) => (
                <span key={i} className="text-slate-500">
                  {s}
                  {i < pkg.typicalSubs.length - 1 ? ", " : ""}
                </span>
              ))}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

function PackageRow({
  pkg,
  totalValue,
  isExpanded,
  isSelfPerform,
  onToggle,
}: {
  pkg: TradePackage;
  totalValue: number;
  isExpanded: boolean;
  isSelfPerform: boolean;
  onToggle: () => void;
}) {
  const pct = (pkg.subtotal / totalValue) * 100;

  return (
    <div
      className={`bg-slate-900 border rounded-xl overflow-hidden transition-all cursor-pointer hover:border-slate-600 ${
        isExpanded ? "border-blue-500" : "border-white/5"
      }`}
      onClick={onToggle}
    >
      <div className="flex items-center gap-4 p-4">
        <span className="text-2xl w-8 text-center">{pkg.icon}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <p className="text-sm font-bold text-white truncate">
              Div {pkg.divisionCode} — {pkg.divisionName}
            </p>
            {isSelfPerform && (
              <span className="text-[9px] px-1.5 py-0.5 bg-slate-800 text-slate-400 rounded font-medium flex-shrink-0">
                Self-perform
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500">{pkg.tradeLabel}</p>
        </div>
        <div className="text-right flex-shrink-0">
          <p className="text-sm font-bold text-white">{fmt(pkg.subtotal)}</p>
          <p className="text-xs text-slate-500">
            {pkg.itemCount} items · {Math.round(pct)}%
          </p>
        </div>
        <div className="w-24 h-2 bg-slate-800 rounded-full overflow-hidden flex-shrink-0">
          <div
            className="h-full rounded-full"
            style={{
              width: `${Math.min(pct, 100)}%`,
              backgroundColor: pkg.color,
            }}
          />
        </div>
        <span className="text-slate-500 text-xs flex-shrink-0">
          {isExpanded ? "▲" : "▼"}
        </span>
      </div>

      {isExpanded && (
        <div className="border-t border-white/5 bg-slate-950/50 p-4">
          <div className="space-y-1 max-h-[200px] overflow-y-auto">
            {pkg.lineItems.map((item) => (
              <div
                key={item.id}
                className="flex justify-between text-xs text-slate-400 py-1.5 border-b border-white/3 last:border-0"
              >
                <span className="truncate pr-2 max-w-[60%]">
                  {item.description}
                </span>
                <span className="font-mono whitespace-nowrap text-slate-300">
                  {item.quantity} {item.unit} · {fmt(item.totalCost)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
