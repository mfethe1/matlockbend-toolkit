"use client";

import { useState, useMemo, useCallback, useRef, useEffect } from "react";
import type { LineItem } from "@/types/estimate";
import { ENVELOPE_SPECS, type HouseEnvelope, type LotData } from "./lot-drilldown";

interface SiteMap2DProps {
  lots: LotData[];
  roads?: { name: string; centerline: [number, number][]; width_ft: number }[];
  boundary?: [number, number][];
  lineItems: LineItem[];
  selectedLotId: string | null;
  onSelectLot: (lotId: string | null) => void;
  onEnvelopeChange: (lotId: string, envelope: HouseEnvelope) => void;
  onGenerateRender?: () => void;
  renderImage?: string | null;
}

function formatCurrency(n: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD", maximumFractionDigits: 0,
  }).format(n);
}

/**
 * Interactive 2D Site Map with actual lot polygon layout.
 * Renders lots in their extracted spatial positions, not a grid.
 */
export function SiteMap2D({
  lots,
  roads,
  boundary,
  lineItems,
  selectedLotId,
  onSelectLot,
  onEnvelopeChange,
  onGenerateRender,
  renderImage,
}: SiteMap2DProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [hoveredLot, setHoveredLot] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const [panStart, setPanStart] = useState({ x: 0, y: 0 });
  const [showLabels, setShowLabels] = useState(true);
  const [showCosts, setShowCosts] = useState(true);
  const [overlayMode, setOverlayMode] = useState<"map" | "render">("map");

  // Calculate bounding box from all lot polygons
  const { viewBox, lotPolygons, roadPaths, boundaryPath, scale } = useMemo(() => {
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;

    // Collect all points to find bounds
    const allPoints: [number, number][] = [];
    
    for (const lot of lots) {
      if (lot.polygon && lot.polygon.length > 0) {
        for (const [x, y] of lot.polygon) {
          allPoints.push([x, y]);
          minX = Math.min(minX, x);
          minY = Math.min(minY, y);
          maxX = Math.max(maxX, x);
          maxY = Math.max(maxY, y);
        }
      }
    }

    if (boundary) {
      for (const [x, y] of boundary) {
        allPoints.push([x, y]);
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x);
        maxY = Math.max(maxY, y);
      }
    }

    if (roads) {
      for (const road of roads) {
        for (const [x, y] of road.centerline) {
          allPoints.push([x, y]);
          minX = Math.min(minX, x);
          minY = Math.min(minY, y);
          maxX = Math.max(maxX, x);
          maxY = Math.max(maxY, y);
        }
      }
    }

    // If no polygons, generate grid-based layout
    if (allPoints.length === 0) {
      const cols = Math.ceil(Math.sqrt(lots.length));
      const lotWidth = 75; // 75ft typical lot width
      const lotDepth = 120; // 120ft typical lot depth
      const gap = 5;
      
      const generatedPolygons: { lot: LotData; polygon: [number, number][] }[] = [];
      
      for (let i = 0; i < lots.length; i++) {
        const col = i % cols;
        const row = Math.floor(i / cols);
        const x = col * (lotWidth + gap);
        const y = row * (lotDepth + gap);
        
        const polygon: [number, number][] = [
          [x, y],
          [x + lotWidth, y],
          [x + lotWidth, y + lotDepth],
          [x, y + lotDepth],
        ];
        
        generatedPolygons.push({ lot: lots[i], polygon });
        
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x + lotWidth);
        maxY = Math.max(maxY, y + lotDepth);
      }
      
      const padding = 30;
      const width = maxX - minX + padding * 2;
      const height = maxY - minY + padding * 2;
      
      return {
        viewBox: `${minX - padding} ${minY - padding} ${width} ${height}`,
        lotPolygons: generatedPolygons.map(({ lot, polygon }) => ({
          lot,
          points: polygon.map(([x, y]) => `${x},${y}`).join(" "),
          center: [
            polygon.reduce((s, p) => s + p[0], 0) / polygon.length,
            polygon.reduce((s, p) => s + p[1], 0) / polygon.length,
          ] as [number, number],
        })),
        roadPaths: [],
        boundaryPath: "",
        scale: Math.max(width, height),
      };
    }

    const padding = Math.max(maxX - minX, maxY - minY) * 0.1;
    const width = maxX - minX + padding * 2;
    const height = maxY - minY + padding * 2;

    // Build lot polygons
    const lotPolygons = lots.map((lot) => {
      const poly = lot.polygon || [];
      const points = poly.map(([x, y]) => `${x},${y}`).join(" ");
      const center: [number, number] = poly.length > 0
        ? [
            poly.reduce((s, p) => s + p[0], 0) / poly.length,
            poly.reduce((s, p) => s + p[1], 0) / poly.length,
          ]
        : [0, 0];
      return { lot, points, center };
    });

    // Build road paths
    const roadPaths = (roads || []).map((road) => ({
      name: road.name,
      width: road.width_ft,
      d: road.centerline.map((p, i) => `${i === 0 ? "M" : "L"} ${p[0]} ${p[1]}`).join(" "),
    }));

    // Build boundary path
    const boundaryPath = boundary
      ? boundary.map((p, i) => `${i === 0 ? "M" : "L"} ${p[0]} ${p[1]}`).join(" ") + " Z"
      : "";

    return {
      viewBox: `${minX - padding} ${minY - padding} ${width} ${height}`,
      lotPolygons,
      roadPaths,
      boundaryPath,
      scale: Math.max(width, height),
    };
  }, [lots, roads, boundary]);

  // Cost allocation per lot
  const lotCosts = useMemo(() => {
    const totalArea = lots.reduce((s, l) => s + l.area, 0);
    const totalCost = lineItems.reduce((s, i) => s + i.totalCost, 0);
    
    return new Map(lots.map((lot) => {
      const fraction = totalArea > 0 ? lot.area / totalArea : 1 / lots.length;
      const spec = ENVELOPE_SPECS[lot.envelope];
      const cost = Math.round(totalCost * fraction * spec.costMultiplier);
      return [lot.id, cost];
    }));
  }, [lots, lineItems]);

  const maxCost = Math.max(...Array.from(lotCosts.values()), 1);

  // Color by cost intensity
  function getCostColor(cost: number, isHovered: boolean, isSelected: boolean): string {
    if (isSelected) return "#3b82f6";
    if (isHovered) return "#60a5fa";
    const intensity = cost / maxCost;
    const r = Math.round(59 + intensity * (239 - 59));
    const g = Math.round(130 + intensity * (68 - 130));
    const b = Math.round(246 + intensity * (68 - 246));
    return `rgb(${r}, ${g}, ${b})`;
  }

  // Pan/zoom handlers
  const handleWheel = useCallback((e: React.WheelEvent) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    setZoom((z) => Math.max(0.3, Math.min(5, z * delta)));
  }, []);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.button === 1 || e.ctrlKey) {
      setIsPanning(true);
      setPanStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
    }
  }, [pan]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (isPanning) {
      setPan({ x: e.clientX - panStart.x, y: e.clientY - panStart.y });
    }
  }, [isPanning, panStart]);

  const handleMouseUp = useCallback(() => {
    setIsPanning(false);
  }, []);

  const fontSize = Math.max(3, scale * 0.015);
  const costFontSize = Math.max(2, scale * 0.01);

  return (
    <div className="bg-slate-900/60 border border-white/10 rounded-2xl overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-white/5">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            🗺️ Interactive Site Map
          </h3>
          <p className="text-xs text-slate-400">
            {lots.length} lots · Click lot for details · Scroll to zoom
          </p>
        </div>
        <div className="flex items-center gap-2">
          {/* Map / Render toggle */}
          {renderImage && (
            <div className="flex bg-slate-800 rounded-lg p-0.5">
              <button
                onClick={() => setOverlayMode("map")}
                className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                  overlayMode === "map"
                    ? "bg-white/10 text-white"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                🗺️ Map
              </button>
              <button
                onClick={() => setOverlayMode("render")}
                className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                  overlayMode === "render"
                    ? "bg-white/10 text-white"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                🎨 3D Render
              </button>
            </div>
          )}
          <button
            onClick={() => setShowLabels(!showLabels)}
            className={`px-2.5 py-1.5 text-xs rounded-lg border transition ${
              showLabels
                ? "bg-blue-500/20 text-blue-400 border-blue-500/30"
                : "text-slate-500 border-slate-700"
            }`}
          >
            Labels
          </button>
          <button
            onClick={() => setShowCosts(!showCosts)}
            className={`px-2.5 py-1.5 text-xs rounded-lg border transition ${
              showCosts
                ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                : "text-slate-500 border-slate-700"
            }`}
          >
            Costs
          </button>
          {onGenerateRender && (
            <button
              onClick={onGenerateRender}
              className="px-3 py-1.5 text-xs rounded-lg bg-purple-600 text-white font-medium hover:bg-purple-700 transition"
            >
              🎨 AI Render
            </button>
          )}
          <button
            onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }); }}
            className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-700 text-slate-400 hover:text-white transition"
          >
            Reset
          </button>
        </div>
      </div>

      {/* Map area */}
      <div
        className="relative h-[500px] bg-slate-950 overflow-hidden cursor-grab active:cursor-grabbing"
        onWheel={handleWheel}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        {/* AI Render overlay */}
        {overlayMode === "render" && renderImage && (
          <img
            src={renderImage}
            alt="AI-generated 3D render"
            className="absolute inset-0 w-full h-full object-contain opacity-90"
          />
        )}

        {/* SVG Map */}
        <svg
          ref={svgRef}
          viewBox={viewBox}
          className={`w-full h-full ${overlayMode === "render" ? "opacity-30" : ""}`}
          style={{
            transform: `scale(${zoom}) translate(${pan.x / zoom}px, ${pan.y / zoom}px)`,
            transformOrigin: "center",
          }}
        >
          {/* Background grid */}
          <defs>
            <pattern id="grid" width={scale * 0.05} height={scale * 0.05} patternUnits="userSpaceOnUse">
              <path d={`M ${scale * 0.05} 0 L 0 0 0 ${scale * 0.05}`} fill="none" stroke="#1e293b" strokeWidth={scale * 0.001} />
            </pattern>
          </defs>
          <rect x={viewBox.split(" ").map(Number)[0]} y={viewBox.split(" ").map(Number)[1]} width={viewBox.split(" ").map(Number)[2]} height={viewBox.split(" ").map(Number)[3]} fill="url(#grid)" />

          {/* Site boundary */}
          {boundaryPath && (
            <path
              d={boundaryPath}
              fill="none"
              stroke="#475569"
              strokeWidth={scale * 0.003}
              strokeDasharray={`${scale * 0.01} ${scale * 0.005}`}
            />
          )}

          {/* Roads */}
          {roadPaths.map((road, i) => (
            <g key={`road-${i}`}>
              <path
                d={road.d}
                fill="none"
                stroke="#334155"
                strokeWidth={road.width * 0.8}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d={road.d}
                fill="none"
                stroke="#64748b"
                strokeWidth={road.width * 0.1}
                strokeDasharray={`${scale * 0.02} ${scale * 0.01}`}
                strokeLinecap="round"
              />
            </g>
          ))}

          {/* Lot polygons */}
          {lotPolygons.map(({ lot, points, center }) => {
            const cost = lotCosts.get(lot.id) || 0;
            const isHovered = hoveredLot === lot.id;
            const isSelected = selectedLotId === lot.id;
            const spec = ENVELOPE_SPECS[lot.envelope];

            return (
              <g
                key={lot.id}
                className="cursor-pointer"
                onMouseEnter={() => setHoveredLot(lot.id)}
                onMouseLeave={() => setHoveredLot(null)}
                onClick={() => onSelectLot(isSelected ? null : lot.id)}
              >
                <polygon
                  points={points}
                  fill={getCostColor(cost, isHovered, isSelected)}
                  fillOpacity={isSelected ? 0.7 : isHovered ? 0.5 : 0.35}
                  stroke={isSelected ? "#3b82f6" : isHovered ? "#60a5fa" : spec.color}
                  strokeWidth={isSelected ? scale * 0.004 : scale * 0.002}
                  className="transition-all duration-150"
                />
                {/* Lot label */}
                {showLabels && (
                  <text
                    x={center[0]}
                    y={center[1] - fontSize * 0.3}
                    textAnchor="middle"
                    fill="white"
                    fontSize={fontSize}
                    fontWeight="bold"
                    className="pointer-events-none select-none"
                  >
                    {lot.name}
                  </text>
                )}
                {/* Cost label */}
                {showCosts && (
                  <text
                    x={center[0]}
                    y={center[1] + fontSize * 0.8}
                    textAnchor="middle"
                    fill="#94a3b8"
                    fontSize={costFontSize}
                    className="pointer-events-none select-none"
                  >
                    {formatCurrency(cost)}
                  </text>
                )}
                {/* Envelope icon */}
                {showLabels && lot.envelope !== "vacant" && (
                  <text
                    x={center[0]}
                    y={center[1] + fontSize * 1.8}
                    textAnchor="middle"
                    fontSize={fontSize * 0.8}
                    className="pointer-events-none select-none"
                  >
                    {spec.icon}
                  </text>
                )}
              </g>
            );
          })}
        </svg>

        {/* Zoom indicator */}
        <div className="absolute bottom-3 left-3 text-xs text-slate-500 bg-slate-900/80 px-2 py-1 rounded">
          {Math.round(zoom * 100)}% · Scroll to zoom · Ctrl+drag to pan
        </div>

        {/* Hovered lot tooltip */}
        {hoveredLot && !selectedLotId && (
          <div className="absolute top-3 right-3 bg-slate-800 border border-slate-700 rounded-xl p-3 shadow-lg min-w-[180px]">
            {(() => {
              const lot = lots.find(l => l.id === hoveredLot);
              if (!lot) return null;
              const cost = lotCosts.get(lot.id) || 0;
              const spec = ENVELOPE_SPECS[lot.envelope];
              return (
                <>
                  <p className="text-sm font-bold text-white">{spec.icon} {lot.name}</p>
                  <p className="text-xs text-slate-400 mt-1">
                    {lot.area.toLocaleString()} sqft · {spec.label}
                  </p>
                  <p className="text-lg font-bold text-emerald-400 mt-1">{formatCurrency(cost)}</p>
                  <p className="text-xs text-slate-500">Click for full breakdown</p>
                </>
              );
            })()}
          </div>
        )}
      </div>

      {/* Legend */}
      <div className="flex items-center justify-between p-3 border-t border-white/5">
        <div className="flex flex-wrap gap-2">
          {Array.from(new Set(lots.map(l => l.envelope))).map(env => {
            const spec = ENVELOPE_SPECS[env];
            return (
              <span key={env} className="inline-flex items-center gap-1 text-xs text-slate-400">
                <span className="w-2.5 h-2.5 rounded" style={{ backgroundColor: spec.color }} />
                {spec.icon} {spec.label}
              </span>
            );
          })}
        </div>
        <span className="text-xs text-slate-500">
          Total: {formatCurrency(Array.from(lotCosts.values()).reduce((s, c) => s + c, 0))}
        </span>
      </div>
    </div>
  );
}
