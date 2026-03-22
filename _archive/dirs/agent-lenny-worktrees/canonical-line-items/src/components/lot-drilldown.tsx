"use client";

import React, { useState, useMemo, useCallback } from "react";
import type { LineItem } from "@/types/estimate";

// ─── Types ──────────────────────────────────────────────────

export interface LotData {
  id: string;
  name: string;
  area: number; // sqft
  polygon?: [number, number][];
  x?: number;
  z?: number;
  w?: number;
  d?: number;
  /** House envelope type applied to this lot */
  envelope: HouseEnvelope;
  /** Line items assigned to this lot */
  assignedItems: string[]; // lineItem IDs
}

export type HouseEnvelope =
  | "ranch"       // Single-story, 1200-1600 sqft
  | "two-story"   // 2-story, 1800-2800 sqft
  | "split-level" // Split-level, 1400-2000 sqft
  | "colonial"    // Colonial, 2200-3200 sqft
  | "vacant"      // Empty lot — no structure
  | "custom";     // User-defined

interface EnvelopeSpec {
  label: string;
  icon: string;
  avgSqft: number;
  stories: number;
  color: string;
  costMultiplier: number; // relative to base cost
  description: string;
}

export const ENVELOPE_SPECS: Record<HouseEnvelope, EnvelopeSpec> = {
  ranch: {
    label: "Ranch",
    icon: "🏡",
    avgSqft: 1400,
    stories: 1,
    color: "#3b82f6",
    costMultiplier: 1.0,
    description: "Single-story, slab-on-grade",
  },
  "two-story": {
    label: "Two-Story",
    icon: "🏠",
    avgSqft: 2400,
    stories: 2,
    color: "#8b5cf6",
    costMultiplier: 1.25,
    description: "Two-story with basement option",
  },
  "split-level": {
    label: "Split-Level",
    icon: "🏘️",
    avgSqft: 1700,
    stories: 1.5,
    color: "#06b6d4",
    costMultiplier: 1.15,
    description: "Multi-level with staggered floors",
  },
  colonial: {
    label: "Colonial",
    icon: "🏛️",
    avgSqft: 2800,
    stories: 2,
    color: "#f59e0b",
    costMultiplier: 1.4,
    description: "Traditional colonial, premium finish",
  },
  vacant: {
    label: "Vacant Lot",
    icon: "🌿",
    avgSqft: 0,
    stories: 0,
    color: "#475569",
    costMultiplier: 0,
    description: "Undeveloped — site work only",
  },
  custom: {
    label: "Custom",
    icon: "✏️",
    avgSqft: 0,
    stories: 0,
    color: "#ec4899",
    costMultiplier: 1.0,
    description: "User-defined parameters",
  },
};

// ─── Cost Allocation Logic ──────────────────────────────────

interface LotCostBreakdown {
  lot: LotData;
  categories: Record<string, { items: LineItem[]; total: number }>;
  lotSubtotal: number;
  perSqftCost: number;
}

/**
 * Allocate line items to lots.
 * For subdivision projects, many line items are site-wide (grading, utilities, roads).
 * We split those proportionally by lot area, and assign lot-specific items directly.
 */
function allocateItemsToLot(
  lot: LotData,
  allItems: LineItem[],
  totalLots: number,
  totalLotArea: number,
): LotCostBreakdown {
  const categories: Record<string, { items: LineItem[]; total: number }> = {};

  // Site-wide categories that get split across all lots
  const SITE_WIDE_CATEGORIES = new Set([
    "Earthwork", "Grading", "Erosion Control", "Stormwater", "Storm Drainage",
    "Utilities", "Water", "Sewer", "Sanitary Sewer", "Roadwork", "Paving",
    "Curb & Gutter", "Sidewalk", "Landscaping", "Signage", "Mobilization",
    "General Conditions", "Bonds & Insurance", "Permits",
  ]);

  // Per-lot categories (applied to each lot with the envelope)
  const PER_LOT_CATEGORIES = new Set([
    "Foundation", "Framing", "Roofing", "Electrical", "Plumbing", "HVAC",
    "Insulation", "Drywall", "Flooring", "Painting", "Trim & Finish",
    "Windows & Doors", "Exterior Finish", "Kitchen", "Bathroom",
  ]);

  const areaFraction = totalLotArea > 0 ? (lot.area / totalLotArea) : (1 / totalLots);
  const spec = ENVELOPE_SPECS[lot.envelope];

  for (const item of allItems) {
    const cat = item.category || "Uncategorized";
    const catUpper = cat.replace(/[-_]/g, " ");
    const isSiteWide = SITE_WIDE_CATEGORIES.has(cat) ||
      Array.from(SITE_WIDE_CATEGORIES).some(sw => catUpper.toLowerCase().includes(sw.toLowerCase()));

    let allocatedCost: number;
    let allocatedItem: LineItem;

    if (isSiteWide) {
      // Split proportionally by area
      allocatedCost = item.totalCost * areaFraction;
      allocatedItem = {
        ...item,
        id: `${lot.id}-${item.id}`,
        totalCost: Math.round(allocatedCost * 100) / 100,
        quantity: Math.round(item.quantity * areaFraction * 100) / 100,
        notes: `${areaFraction > 0 ? (areaFraction * 100).toFixed(1) : "equal"}% of site-wide`,
      };
    } else if (lot.envelope === "vacant") {
      // Vacant lots only get site-wide costs
      continue;
    } else {
      // Per-lot items: apply envelope cost multiplier
      allocatedCost = (item.totalCost / totalLots) * spec.costMultiplier;
      allocatedItem = {
        ...item,
        id: `${lot.id}-${item.id}`,
        totalCost: Math.round(allocatedCost * 100) / 100,
        quantity: Math.round((item.quantity / totalLots) * 100) / 100,
        notes: `${spec.label} envelope (${spec.costMultiplier}x)`,
      };
    }

    if (!categories[cat]) {
      categories[cat] = { items: [], total: 0 };
    }
    categories[cat].items.push(allocatedItem);
    categories[cat].total += allocatedItem.totalCost;
  }

  const lotSubtotal = Object.values(categories).reduce((s, c) => s + c.total, 0);
  const livableArea = spec.avgSqft > 0 ? spec.avgSqft : lot.area;

  return {
    lot,
    categories,
    lotSubtotal,
    perSqftCost: livableArea > 0 ? lotSubtotal / livableArea : 0,
  };
}

// ─── Lot Drilldown Panel ────────────────────────────────────

interface LotDrilldownProps {
  lot: LotData;
  lineItems: LineItem[];
  allLots: LotData[];
  onClose: () => void;
  onEnvelopeChange: (lotId: string, envelope: HouseEnvelope) => void;
}

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(n);
}

export function LotDrilldownPanel({
  lot,
  lineItems,
  allLots,
  onClose,
  onEnvelopeChange,
}: LotDrilldownProps) {
  const [expandedCat, setExpandedCat] = useState<string | null>(null);
  const spec = ENVELOPE_SPECS[lot.envelope];

  const totalLotArea = allLots.reduce((s, l) => s + l.area, 0);
  const breakdown = useMemo(
    () => allocateItemsToLot(lot, lineItems, allLots.length, totalLotArea),
    [lot, lineItems, allLots, totalLotArea],
  );

  const sortedCategories = useMemo(
    () =>
      Object.entries(breakdown.categories).sort(
        (a, b) => b[1].total - a[1].total,
      ),
    [breakdown],
  );

  return (
    <div className="bg-slate-900 border border-slate-700 rounded-2xl overflow-hidden shadow-2xl w-full max-w-md">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-gradient-to-r from-slate-900 to-slate-800">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              {spec.icon} {lot.name}
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              {lot.area.toLocaleString()} sqft lot ·{" "}
              {spec.avgSqft > 0 ? `${spec.avgSqft.toLocaleString()} sqft home` : "No structure"}
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-slate-500 hover:text-white transition-colors text-lg"
          >
            ✕
          </button>
        </div>
      </div>

      {/* Envelope Selector */}
      <div className="p-4 border-b border-slate-800">
        <p className="text-xs text-slate-500 uppercase tracking-wider font-bold mb-2">
          House Type
        </p>
        <div className="grid grid-cols-3 gap-2">
          {(Object.keys(ENVELOPE_SPECS) as HouseEnvelope[]).map((env) => {
            const s = ENVELOPE_SPECS[env];
            const isActive = lot.envelope === env;
            return (
              <button
                key={env}
                onClick={() => onEnvelopeChange(lot.id, env)}
                className={`p-2 rounded-lg text-center transition-all text-xs ${
                  isActive
                    ? "bg-blue-600/20 border-blue-500 border text-white"
                    : "bg-slate-800/50 border border-slate-700 text-slate-400 hover:border-slate-600"
                }`}
              >
                <span className="text-lg block">{s.icon}</span>
                <span className="font-medium">{s.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Cost Summary */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/50">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider">
              Lot Total
            </p>
            <p className="text-2xl font-bold text-white">
              {fmt(breakdown.lotSubtotal)}
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider">
              Per Sqft
            </p>
            <p className="text-2xl font-bold text-blue-400">
              {fmt(breakdown.perSqftCost)}
            </p>
          </div>
        </div>
      </div>

      {/* Category Breakdown */}
      <div className="max-h-[300px] overflow-y-auto">
        {sortedCategories.map(([cat, data]) => (
          <div key={cat} className="border-b border-slate-800/50 last:border-0">
            <button
              onClick={() =>
                setExpandedCat(expandedCat === cat ? null : cat)
              }
              className="w-full flex justify-between items-center px-4 py-3 hover:bg-slate-800/30 transition-colors"
            >
              <span className="text-sm text-slate-300 font-medium">
                {cat}{" "}
                <span className="text-slate-500 text-xs">
                  ({data.items.length})
                </span>
              </span>
              <span className="text-sm font-mono text-white">
                {fmt(data.total)}
              </span>
            </button>

            {expandedCat === cat && (
              <div className="px-4 pb-3 space-y-1">
                {data.items.map((item) => (
                  <div
                    key={item.id}
                    className="flex justify-between text-xs text-slate-400 py-1 border-b border-slate-800/30 last:border-0"
                  >
                    <span className="truncate pr-2 max-w-[60%]">
                      {item.description}
                    </span>
                    <span className="font-mono whitespace-nowrap">
                      {item.quantity} {item.unit} @ {fmt(item.unitCost)} ={" "}
                      {fmt(item.totalCost)}
                    </span>
                  </div>
                ))}
                {data.items.length > 0 && data.items[0].notes && (
                  <p className="text-[10px] text-slate-600 italic mt-1">
                    {data.items[0].notes}
                  </p>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Lot Grid Summary ───────────────────────────────────────

interface LotGridProps {
  lots: LotData[];
  lineItems: LineItem[];
  selectedLotId: string | null;
  onSelectLot: (lotId: string | null) => void;
  onEnvelopeChange: (lotId: string, envelope: HouseEnvelope) => void;
}

export function LotGrid({
  lots,
  lineItems,
  selectedLotId,
  onSelectLot,
  onEnvelopeChange,
}: LotGridProps) {
  const totalLotArea = lots.reduce((s, l) => s + l.area, 0);

  const lotCosts = useMemo(() => {
    return lots.map((lot) => {
      const b = allocateItemsToLot(lot, lineItems, lots.length, totalLotArea);
      return { lot, total: b.lotSubtotal, perSqft: b.perSqftCost };
    });
  }, [lots, lineItems, totalLotArea]);

  const projectTotal = lotCosts.reduce((s, lc) => s + lc.total, 0);

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h3 className="text-lg font-bold text-white">
          📊 Per-Lot Cost Breakdown
        </h3>
        <p className="text-sm text-slate-400">
          {lots.length} lots · {fmt(projectTotal)} total
        </p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {lotCosts.map(({ lot, total, perSqft }) => {
          const spec = ENVELOPE_SPECS[lot.envelope];
          const isSelected = selectedLotId === lot.id;

          return (
            <button
              key={lot.id}
              onClick={() => onSelectLot(isSelected ? null : lot.id)}
              className={`p-3 rounded-xl text-left transition-all ${
                isSelected
                  ? "bg-blue-600/20 border-blue-500 border-2 scale-[1.02]"
                  : "bg-slate-800/50 border border-slate-700 hover:border-slate-600"
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                <span className="text-lg">{spec.icon}</span>
                <span className="text-sm font-bold text-white truncate">
                  {lot.name}
                </span>
              </div>
              <p className="text-lg font-bold text-white">{fmt(total)}</p>
              <p className="text-xs text-slate-500">
                {fmt(perSqft)}/sqft · {lot.area.toLocaleString()} sqft
              </p>
              <div
                className="h-1 rounded-full mt-2"
                style={{
                  background: `linear-gradient(90deg, ${spec.color} ${Math.min((total / projectTotal) * lots.length * 100, 100)}%, transparent 0)`,
                }}
              />
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ─── Lot Builder (auto-generate lots from extraction data) ──

/**
 * Build lot data from extraction rooms/line items.
 * For civil/subdivision projects, rooms = lots.
 */
export function buildLotsFromEstimate(
  rooms: Array<{ id: string; name: string; area: number; polygon?: [number, number][] }>,
  defaultEnvelope: HouseEnvelope = "ranch",
): LotData[] {
  return rooms.map((room) => ({
    id: room.id || `lot-${room.name.toLowerCase().replace(/\s+/g, "-")}`,
    name: room.name,
    area: room.area || 7500, // default lot size
    polygon: room.polygon,
    envelope: room.name.toLowerCase().includes("vacant") ? "vacant" : defaultEnvelope,
    assignedItems: [],
  }));
}
