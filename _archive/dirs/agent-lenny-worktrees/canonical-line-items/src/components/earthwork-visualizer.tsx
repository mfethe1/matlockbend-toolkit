"use client";

import React, { useMemo, useState } from "react";
import {
  computeEarthwork,
  generateSampleTerrain,
  generateDesignSurface,
  estimateEarthworkCost,
  type EarthworkResult,
  type CellEarthwork,
  type TerrainGrid,
} from "@/lib/earthwork-engine";

interface EarthworkVisualizerProps {
  /** Override terrain dims. Defaults to 800x600 ft, 25ft cells */
  widthFt?: number;
  heightFt?: number;
  cellSize?: number;
  baseElevation?: number;
  reliefFt?: number;
  targetElevation?: number;
  slopePercent?: number;
}

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(n);
}

function getCellColor(cell: CellEarthwork): string {
  if (cell.type === "balanced") return "#1e293b";
  if (cell.type === "cut") {
    const intensity = Math.min(Math.abs(cell.delta) / 8, 1);
    const r = Math.round(239 * intensity + 30 * (1 - intensity));
    const g = Math.round(68 * intensity + 41 * (1 - intensity));
    const b = Math.round(68 * intensity + 59 * (1 - intensity));
    return `rgb(${r},${g},${b})`;
  }
  // fill
  const intensity = Math.min(Math.abs(cell.delta) / 8, 1);
  const r = Math.round(34 * intensity + 30 * (1 - intensity));
  const g = Math.round(197 * intensity + 41 * (1 - intensity));
  const b = Math.round(94 * intensity + 59 * (1 - intensity));
  return `rgb(${r},${g},${b})`;
}

export function EarthworkVisualizer({
  widthFt = 800,
  heightFt = 600,
  cellSize = 25,
  baseElevation = 750,
  reliefFt = 8,
  targetElevation,
  slopePercent = 1.5,
}: EarthworkVisualizerProps) {
  const [slopeDir, setSlopeDir] = useState<"north" | "south" | "east" | "west">("south");
  const [designElev, setDesignElev] = useState(targetElevation ?? baseElevation - 2);

  const { existing, design, result, cost } = useMemo(() => {
    const existing = generateSampleTerrain(widthFt, heightFt, cellSize, baseElevation, reliefFt);
    const design = generateDesignSurface(existing, designElev, slopePercent, slopeDir);
    const result = computeEarthwork(existing, design, { includeCellData: true });
    const cost = estimateEarthworkCost(result);
    return { existing, design, result, cost };
  }, [widthFt, heightFt, cellSize, baseElevation, reliefFt, designElev, slopePercent, slopeDir]);

  const cellPx = useMemo(() => {
    const maxCells = Math.max(existing.cols, existing.rows);
    return Math.max(Math.min(600 / maxCells, 24), 4);
  }, [existing]);

  return (
    <div className="bg-slate-900 border border-white/5 rounded-2xl p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            ⛏️ Volumetric Earthwork Analysis
          </h3>
          <p className="text-xs text-slate-400 mt-1">
            Physics-based cut/fill from terrain mesh — {existing.cols}×{existing.rows} grid, {cellSize}&apos; cells
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs text-slate-500">Earthwork Total</p>
          <p className="text-xl font-bold text-white">{fmt(cost.totalCost)}</p>
        </div>
      </div>

      {/* Volume Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-red-950/30 border border-red-900/30 rounded-xl p-3">
          <p className="text-[10px] text-red-400 uppercase tracking-wider font-bold">Cut Volume</p>
          <p className="text-lg font-bold text-red-300">{result.cutVolumeCY.toLocaleString()} CY</p>
          <p className="text-xs text-red-400/60">Max depth: {result.maxCutDepth}&apos; · Avg: {result.avgCutDepth}&apos;</p>
        </div>
        <div className="bg-green-950/30 border border-green-900/30 rounded-xl p-3">
          <p className="text-[10px] text-green-400 uppercase tracking-wider font-bold">Fill Volume</p>
          <p className="text-lg font-bold text-green-300">{result.fillVolumeCY.toLocaleString()} CY</p>
          <p className="text-xs text-green-400/60">Max depth: {result.maxFillDepth}&apos; · Avg: {result.avgFillDepth}&apos;</p>
        </div>
        <div className="bg-slate-800/50 border border-white/5 rounded-xl p-3">
          <p className="text-[10px] text-slate-400 uppercase tracking-wider font-bold">Net Volume</p>
          <p className={`text-lg font-bold ${result.netVolumeCY > 0 ? "text-red-300" : result.netVolumeCY < 0 ? "text-green-300" : "text-slate-300"}`}>
            {result.netVolumeCY > 0 ? "+" : ""}{result.netVolumeCY.toLocaleString()} CY
          </p>
          <p className="text-xs text-slate-500">
            {result.isBalanced ? "✅ Site balanced" : result.netVolumeCY > 0 ? "Export needed" : "Import needed"}
          </p>
        </div>
        <div className="bg-slate-800/50 border border-white/5 rounded-xl p-3">
          <p className="text-[10px] text-slate-400 uppercase tracking-wider font-bold">Haul Cost</p>
          <p className="text-lg font-bold text-amber-300">{fmt(result.estimatedHaulCost)}</p>
          <p className="text-xs text-slate-500">
            {result.exportVolumeCY > 0 && `${result.exportVolumeCY.toLocaleString()} CY export`}
            {result.importVolumeCY > 0 && `${result.importVolumeCY.toLocaleString()} CY import`}
          </p>
        </div>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap gap-4 items-center">
        <div>
          <label className="text-[10px] text-slate-500 uppercase tracking-wider font-bold block mb-1">
            Design Elevation (ft)
          </label>
          <input
            type="range"
            min={baseElevation - reliefFt * 2}
            max={baseElevation + reliefFt * 2}
            step={0.5}
            value={designElev}
            onChange={(e) => setDesignElev(parseFloat(e.target.value))}
            className="w-40"
          />
          <span className="text-xs text-slate-400 ml-2">{designElev.toFixed(1)}&apos;</span>
        </div>
        <div>
          <label className="text-[10px] text-slate-500 uppercase tracking-wider font-bold block mb-1">
            Drainage Direction
          </label>
          <div className="flex gap-1">
            {(["north", "south", "east", "west"] as const).map((dir) => (
              <button
                key={dir}
                onClick={() => setSlopeDir(dir)}
                className={`px-2 py-1 text-xs rounded-lg transition-all ${
                  slopeDir === dir
                    ? "bg-blue-600 text-white"
                    : "bg-slate-800 text-slate-400 hover:text-white"
                }`}
              >
                {dir === "north" ? "↑ N" : dir === "south" ? "↓ S" : dir === "east" ? "→ E" : "← W"}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Heatmap */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <p className="text-[10px] text-slate-500 uppercase tracking-wider font-bold">
            Cut/Fill Heatmap
          </p>
          <div className="flex items-center gap-3 text-[10px] text-slate-500">
            <span className="flex items-center gap-1">
              <span className="inline-block w-3 h-3 rounded-sm bg-red-600" /> Cut
            </span>
            <span className="flex items-center gap-1">
              <span className="inline-block w-3 h-3 rounded-sm bg-green-600" /> Fill
            </span>
            <span className="flex items-center gap-1">
              <span className="inline-block w-3 h-3 rounded-sm bg-slate-700" /> Grade
            </span>
          </div>
        </div>
        <div
          className="inline-grid border border-white/5 rounded-lg overflow-hidden"
          style={{
            gridTemplateColumns: `repeat(${existing.cols}, ${cellPx}px)`,
            gap: "1px",
            backgroundColor: "#0f172a",
          }}
        >
          {result.cellData?.map((cell, i) => (
            <div
              key={i}
              className="group relative"
              style={{
                width: cellPx,
                height: cellPx,
                backgroundColor: getCellColor(cell),
              }}
              title={`[${cell.row},${cell.col}] ${cell.existingElev.toFixed(1)}' → ${cell.designElev.toFixed(1)}' | ${cell.type} ${Math.abs(cell.delta).toFixed(1)}' | ${cell.volumeCY.toFixed(0)} CY`}
            />
          ))}
        </div>
      </div>

      {/* Cost Breakdown */}
      <div>
        <p className="text-[10px] text-slate-500 uppercase tracking-wider font-bold mb-3">
          Cost Breakdown
        </p>
        <div className="bg-slate-950 border border-white/5 rounded-xl overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-slate-500 border-b border-white/5">
                <th className="text-left p-2 font-medium">Line Item</th>
                <th className="text-right p-2 font-medium">Qty</th>
                <th className="text-right p-2 font-medium">Unit</th>
                <th className="text-right p-2 font-medium">Unit Cost</th>
                <th className="text-right p-2 font-medium">Total</th>
              </tr>
            </thead>
            <tbody>
              {cost.breakdown.map((item, i) => (
                <tr key={i} className="border-b border-white/3 text-slate-300 hover:bg-slate-900/50">
                  <td className="p-2">{item.item}</td>
                  <td className="p-2 text-right font-mono">{item.quantity.toLocaleString()}</td>
                  <td className="p-2 text-right text-slate-500">{item.unit}</td>
                  <td className="p-2 text-right font-mono">{fmt(item.unitCost)}</td>
                  <td className="p-2 text-right font-mono font-bold">{fmt(item.total)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="text-white font-bold border-t border-white/10">
                <td className="p-2" colSpan={4}>Total Earthwork</td>
                <td className="p-2 text-right font-mono text-blue-400">{fmt(cost.totalCost)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>
    </div>
  );
}
