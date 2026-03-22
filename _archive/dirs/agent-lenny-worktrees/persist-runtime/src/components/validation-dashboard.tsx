"use client";

import { useMemo } from "react";
import type { LineItem } from "@/types/estimate";

interface ValidationDashboardProps {
  lineItems: LineItem[];
  approved: Record<string, boolean>;
}

interface CategoryHealth {
  name: string;
  itemCount: number;
  totalCost: number;
  avgConfidence: number;
  flaggedCount: number;
  approvedCount: number;
  minConfidence: number;
  maxConfidence: number;
}

export function ValidationDashboard({ lineItems, approved }: ValidationDashboardProps) {
  const stats = useMemo(() => {
    const total = lineItems.length;
    const highConf = lineItems.filter((i) => i.confidence >= 0.9).length;
    const medConf = lineItems.filter((i) => i.confidence >= 0.7 && i.confidence < 0.9).length;
    const lowConf = lineItems.filter((i) => i.confidence < 0.7).length;
    const flagged = lineItems.filter(
      (i) => i.confidence < 0.9 || i.needsReview || i.syntheticAudit
    ).length;
    const verified = Object.values(approved).filter(Boolean).length;
    const totalCost = lineItems.reduce((s, i) => s + i.totalCost, 0);
    const editedItems = lineItems.filter((i) => i.source === "adjusted").length;
    const avgConfidence =
      lineItems.length > 0
        ? lineItems.reduce((s, i) => s + i.confidence, 0) / lineItems.length
        : 0;

    return { total, highConf, medConf, lowConf, flagged, verified, totalCost, editedItems, avgConfidence };
  }, [lineItems, approved]);

  const criticalFindings = useMemo(() => {
    return lineItems
      .filter((i) => i.needsReview || i.syntheticAudit)
      .slice(0, 12)
      .map((i) => ({
        itemId: i.id,
        description: i.description,
        reason: i.reviewReason || i.notes || "Review needed",
      }));
  }, [lineItems]);

  const categories = useMemo(() => {
    const catMap: Record<string, CategoryHealth> = {};

    for (const item of lineItems) {
      if (!catMap[item.category]) {
        catMap[item.category] = {
          name: item.category,
          itemCount: 0,
          totalCost: 0,
          avgConfidence: 0,
          flaggedCount: 0,
          approvedCount: 0,
          minConfidence: 1,
          maxConfidence: 0,
        };
      }
      const cat = catMap[item.category];
      cat.itemCount++;
      cat.totalCost += item.totalCost;
      cat.avgConfidence += item.confidence;
      if (item.confidence < 0.9 || item.needsReview || item.syntheticAudit) cat.flaggedCount++;
      if (approved[item.id]) cat.approvedCount++;
      cat.minConfidence = Math.min(cat.minConfidence, item.confidence);
      cat.maxConfidence = Math.max(cat.maxConfidence, item.confidence);
    }

    return Object.values(catMap)
      .map((cat) => ({
        ...cat,
        avgConfidence: cat.itemCount > 0 ? cat.avgConfidence / cat.itemCount : 0,
      }))
      .sort((a, b) => a.avgConfidence - b.avgConfidence);
  }, [lineItems, approved]);

  const readinessPercent =
    stats.flagged > 0
      ? Math.round((stats.verified / stats.flagged) * 100)
      : 100;

  const readinessColor =
    readinessPercent >= 100
      ? "text-green-600"
      : readinessPercent >= 50
      ? "text-yellow-600"
      : "text-red-600";

  return (
    <div className="bg-white rounded-lg shadow-md p-6 mb-8">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Validation Dashboard</h2>
        <div className={`text-lg font-bold ${readinessColor}`}>
          {readinessPercent >= 100 ? "✅ Ready to Export" : `⚠️ ${readinessPercent}% Verified`}
        </div>
      </div>

      {/* Overview Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4 mb-6">
        <StatCard label="Total Items" value={stats.total} icon="📋" />
        <StatCard
          label="High Confidence"
          value={stats.highConf}
          icon="🟢"
          subtext={`${Math.round((stats.highConf / stats.total) * 100)}%`}
        />
        <StatCard
          label="Medium Confidence"
          value={stats.medConf}
          icon="🟡"
          subtext={`${Math.round((stats.medConf / stats.total) * 100)}%`}
        />
        <StatCard
          label="Low Confidence"
          value={stats.lowConf}
          icon="🔴"
          subtext={`${Math.round((stats.lowConf / stats.total) * 100)}%`}
        />
        <StatCard
          label="Needs Review"
          value={stats.flagged}
          icon="⚠️"
          subtext={`${stats.verified} verified`}
        />
        <StatCard label="Manually Edited" value={stats.editedItems} icon="✏️" />
      </div>

      {/* Confidence Bar */}
      <div className="mb-6">
        <div className="flex justify-between text-sm text-gray-600 mb-1">
          <span>Overall Confidence</span>
          <span className="font-medium">{Math.round(stats.avgConfidence * 100)}%</span>
        </div>
        <div className="h-4 bg-gray-100 rounded-full overflow-hidden flex">
          <div
            className="bg-green-500 transition-all"
            style={{ width: `${(stats.highConf / stats.total) * 100}%` }}
            title={`High: ${stats.highConf} items`}
          />
          <div
            className="bg-yellow-400 transition-all"
            style={{ width: `${(stats.medConf / stats.total) * 100}%` }}
            title={`Medium: ${stats.medConf} items`}
          />
          <div
            className="bg-red-400 transition-all"
            style={{ width: `${(stats.lowConf / stats.total) * 100}%` }}
            title={`Low: ${stats.lowConf} items`}
          />
        </div>
        <div className="flex justify-between text-[10px] text-gray-400 mt-1">
          <span>🟢 High ≥90%</span>
          <span>🟡 70-89%</span>
          <span>🔴 &lt;70%</span>
        </div>
      </div>

      {/* Category Health */}
      {criticalFindings.length > 0 && (
        <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4">
          <h3 className="text-lg font-semibold text-red-900 mb-3">⚠️ Critical Placement Checks</h3>
          <div className="space-y-2">
            {criticalFindings.map((finding) => (
              <div key={finding.itemId} className="bg-white/80 border border-red-100 rounded px-3 py-2">
                <p className="text-xs font-mono text-red-800">{finding.itemId}</p>
                <p className="text-sm font-medium text-red-900">{finding.description}</p>
                <p className="text-xs text-red-700 mt-1">{finding.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <h3 className="text-lg font-semibold text-gray-900 mb-3">Category Health</h3>
      <div className="space-y-2">
        {categories.map((cat) => {
          const confPct = Math.round(cat.avgConfidence * 100);
          const healthColor =
            confPct >= 90
              ? "border-green-200 bg-green-50/50"
              : confPct >= 70
              ? "border-yellow-200 bg-yellow-50/50"
              : "border-red-200 bg-red-50/50";

          return (
            <div
              key={cat.name}
              className={`border rounded-lg p-3 ${healthColor} flex items-center justify-between`}
            >
              <div className="flex items-center gap-3">
                <span className="text-sm font-medium text-gray-900">{cat.name}</span>
                <span className="text-xs text-gray-500">{cat.itemCount} items</span>
                {cat.flaggedCount > 0 && (
                  <span className="text-xs bg-red-100 text-red-700 px-1.5 py-0.5 rounded">
                    {cat.flaggedCount} flagged
                  </span>
                )}
                {cat.approvedCount > 0 && (
                  <span className="text-xs bg-green-100 text-green-700 px-1.5 py-0.5 rounded">
                    {cat.approvedCount} verified
                  </span>
                )}
              </div>
              <div className="flex items-center gap-4">
                <span className="text-sm font-medium text-gray-700">
                  ${cat.totalCost.toLocaleString()}
                </span>
                <span
                  className={`text-sm font-bold ${
                    confPct >= 90
                      ? "text-green-700"
                      : confPct >= 70
                      ? "text-yellow-700"
                      : "text-red-700"
                  }`}
                >
                  {confPct}%
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  icon,
  subtext,
}: {
  label: string;
  value: number;
  icon: string;
  subtext?: string;
}) {
  return (
    <div className="border border-gray-200 rounded-lg p-3">
      <div className="flex items-center gap-1.5">
        <span className="text-lg">{icon}</span>
        <span className="text-xs text-gray-500 uppercase tracking-wide">{label}</span>
      </div>
      <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
      {subtext && <p className="text-xs text-gray-400 mt-0.5">{subtext}</p>}
    </div>
  );
}
