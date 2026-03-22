"use client";

import React, { useState, useMemo, Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Grid, Html, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import type { LineItem } from "@/types/estimate";
import { mapLineItemToParametricPrimitive } from "@/lib/3d/parametric-primitives";

// ─── Types ──────────────────────────────────────────────────

interface WallSegment {
  start: [number, number];
  end: [number, number];
  height: number;
  thickness: number;
  color?: string;
}

interface RoomLabel {
  position: [number, number];
  name: string;
  area?: number;
}

interface FloorPlan3DProps {
  walls: WallSegment[];
  rooms?: RoomLabel[];
  title?: string;
  showMeasurements?: boolean;
  lineItems?: LineItem[];
  onWallClick?: (index: number) => void;
}

interface SiteModel3DProps {
  modelUrl?: string;
  title?: string;
}

// ─── Trade/Category → 3D visual config ──────────────────────

interface TradeVisual {
  icon: string;
  color: string;
  shape: "box" | "cylinder" | "sphere" | "pipe" | "panel" | "wire";
  yOffset: number;
  scale: [number, number, number];
  modelUrl?: string; // GLB model URL from fal.ai
}

const TRADE_VISUALS: Record<string, TradeVisual> = {
  Plumbing:    { icon: "🔧", color: "#3b82f6", shape: "cylinder", yOffset: 0.3, scale: [0.15, 0.6, 0.15] },
  Electrical:  { icon: "⚡", color: "#eab308", shape: "box",      yOffset: 1.5, scale: [0.12, 0.12, 0.04] },
  HVAC:        { icon: "❄️", color: "#06b6d4", shape: "box",      yOffset: 2.5, scale: [0.8, 0.5, 0.4] },
  Flooring:    { icon: "⬜", color: "#a3a3a3", shape: "panel",    yOffset: 0.01, scale: [1, 0.02, 1] },
  Drywall:     { icon: "🧱", color: "#d4c5a9", shape: "panel",    yOffset: 1.35, scale: [0.05, 2.7, 1] },
  Framing:     { icon: "🪵", color: "#92400e", shape: "box",      yOffset: 1.35, scale: [0.08, 2.7, 0.04] },
  Painting:    { icon: "🎨", color: "#c084fc", shape: "panel",    yOffset: 1.35, scale: [0.02, 2.7, 1] },
  Roofing:     { icon: "🏠", color: "#78716c", shape: "panel",    yOffset: 2.8, scale: [2, 0.05, 2] },
  Doors:       { icon: "🚪", color: "#7c3aed", shape: "box",      yOffset: 1.0, scale: [0.08, 2.0, 0.9] },
  Windows:     { icon: "🪟", color: "#38bdf8", shape: "box",      yOffset: 1.6, scale: [0.06, 1.0, 0.8] },
  Concrete:    { icon: "🧱", color: "#6b7280", shape: "panel",    yOffset: -0.05, scale: [2, 0.1, 2] },
  Trim:        { icon: "📏", color: "#f59e0b", shape: "box",      yOffset: 0.08, scale: [1, 0.08, 0.03] },
  Insulation:  { icon: "🧶", color: "#fb923c", shape: "panel",    yOffset: 1.35, scale: [0.1, 2.5, 0.9] },
};

const LAYER_CONFIG = [
  { id: "structure",    label: "Structure",     icon: "🧱", categories: ["Framing", "Drywall", "Concrete"] },
  { id: "mechanical",   label: "Mechanical",    icon: "⚙️", categories: ["Plumbing", "HVAC"] },
  { id: "electrical",   label: "Electrical",    icon: "⚡", categories: ["Electrical"] },
  { id: "finishes",     label: "Finishes",      icon: "🎨", categories: ["Flooring", "Painting", "Trim"] },
  { id: "envelope",     label: "Envelope",      icon: "🏠", categories: ["Roofing", "Windows", "Doors", "Insulation"] },
  { id: "walls",        label: "Walls",         icon: "🔲", categories: [] },
  { id: "measurements", label: "Measurements",  icon: "📏", categories: [] },
  { id: "rooms",        label: "Room Labels",   icon: "🏷️", categories: [] },
  { id: "grid",         label: "Grid",          icon: "📐", categories: [] },
] as const;

// ─── 3D Trade Element ───────────────────────────────────────

// ─── GLB Model Loader ───────────────────────────────────────

function GLBModelElement({
  url,
  position,
  scale = 0.5,
  isSelected,
  color: _color,
  onClick,
}: {
  url: string;
  position: [number, number, number];
  scale?: number;
  isSelected: boolean;
  color: string;
  onClick?: () => void;
}) {
  const { scene } = useGLTF(url);
  const clonedScene = useMemo(() => {
    const clone = scene.clone(true);
    // Apply selection highlight
    clone.traverse((child) => {
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        if (isSelected) {
          mesh.material = new THREE.MeshStandardMaterial({
            color: "#22c55e",
            emissive: "#22c55e",
            emissiveIntensity: 0.3,
          });
        }
      }
    });
    return clone;
  }, [scene, isSelected]);

  return (
    <primitive
      object={clonedScene}
      position={position}
      scale={[scale, scale, scale]}
      onClick={(e: { stopPropagation: () => void }) => {
        e.stopPropagation();
        onClick?.();
      }}
    />
  );
}

// ─── 3D Trade Element ───────────────────────────────────────

function renderParametricGeometry(item: LineItem, visual: TradeVisual) {
  const primitive = mapLineItemToParametricPrimitive(item);
  if (!primitive) return null;

  const { type, dimensions } = primitive;
  const length = Math.max(dimensions.length, 0.05);
  const width = Math.max(dimensions.width, 0.05);
  const height = Math.max(dimensions.height, 0.05);

  switch (type) {
    case "pipe":
    case "conduit":
    case "column": {
      const radius = Math.max((dimensions.diameter ?? width) / 2, 0.02);
      return <cylinderGeometry args={[radius, radius, height, 16]} />;
    }
    case "wall":
    case "foundation":
    case "slab":
    case "beam":
      return <boxGeometry args={[length, height, width]} />;
    case "trench":
      // Render trench as a cut volume approximation.
      return <boxGeometry args={[length, Math.max(height, 0.1), width]} />;
    default:
      return <boxGeometry args={visual.scale} />;
  }
}

function TradeElement({
  item,
  position,
  visual,
  isSelected,
  onSelect,
}: {
  item: LineItem;
  position: [number, number, number];
  visual: TradeVisual;
  isSelected: boolean;
  onSelect: () => void;
}) {
  const [hovered, setHovered] = useState(false);
  const activeColor = isSelected ? "#22c55e" : hovered ? "#fbbf24" : visual.color;

  // Prefer dimensionally-accurate parametric primitives; only use GLB as fallback.
  const primitive = useMemo(() => mapLineItemToParametricPrimitive(item), [item]);
  const modelUrl = primitive ? undefined : ((item as LineItem & { modelUrl?: string }).modelUrl || visual.modelUrl);

  const geometry = useMemo(() => {
    const parametric = renderParametricGeometry(item, visual);
    if (parametric) return parametric;

    switch (visual.shape) {
      case "cylinder":
        return <cylinderGeometry args={[visual.scale[0], visual.scale[0], visual.scale[1], 8]} />;
      case "sphere":
        return <sphereGeometry args={[visual.scale[0], 12, 12]} />;
      case "pipe":
        return <cylinderGeometry args={[0.04, 0.04, visual.scale[1], 6]} />;
      case "panel":
        return <boxGeometry args={visual.scale} />;
      case "wire":
        return <cylinderGeometry args={[0.02, 0.02, visual.scale[1], 4]} />;
      default:
        return <boxGeometry args={visual.scale} />;
    }
  }, [item, visual]);

  return (
    <group>
      {modelUrl ? (
        <Suspense fallback={
          <mesh position={position}>
            <boxGeometry args={visual.scale} />
            <meshStandardMaterial color={visual.color} transparent opacity={0.5} wireframe />
          </mesh>
        }>
          <GLBModelElement
            url={modelUrl}
            position={position}
            isSelected={isSelected}
            color={activeColor}
            onClick={() => onSelect()}
          />
        </Suspense>
      ) : (
        <mesh
          position={position}
          onClick={(e) => { e.stopPropagation(); onSelect(); }}
          onPointerOver={() => setHovered(true)}
          onPointerOut={() => setHovered(false)}
        >
          {geometry}
          <meshStandardMaterial
            color={activeColor}
            transparent
            opacity={isSelected ? 0.95 : 0.75}
            emissive={isSelected ? activeColor : "#000000"}
            emissiveIntensity={isSelected ? 0.3 : 0}
          />
        </mesh>
      )}

      {/* Cost label on hover/select */}
      {(hovered || isSelected) && (
        <Html
          position={[position[0], position[1] + 0.5, position[2]]}
          center
          style={{
            fontSize: "10px",
            color: "#fff",
            background: "rgba(15,23,42,0.92)",
            padding: "4px 8px",
            borderRadius: "4px",
            border: `1px solid ${visual.color}44`,
            pointerEvents: "none",
            whiteSpace: "nowrap",
            fontFamily: "monospace",
            maxWidth: "200px",
          }}
        >
          <div style={{ fontWeight: "bold", marginBottom: "2px" }}>
            {visual.icon} {item.description.length > 30
              ? item.description.slice(0, 28) + "…"
              : item.description}
          </div>
          <div style={{ color: "#4ade80" }}>
            ${item.totalCost.toLocaleString()} ({item.quantity} {item.unit} × ${item.unitCost})
          </div>
        </Html>
      )}
    </group>
  );
}

// ─── Plumbing Pipe Run ──────────────────────────────────────

function PipeRun({ from, to, color = "#3b82f6" }: { from: [number, number, number]; to: [number, number, number]; color?: string }) {
  const lineObj = useMemo(() => {
    const geom = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(...from),
      new THREE.Vector3(from[0], from[1], to[2]),
      new THREE.Vector3(...to),
    ]);
    const mat = new THREE.LineBasicMaterial({ color, linewidth: 2 });
    return new THREE.Line(geom, mat);
  }, [from, to, color]);

  return <primitive object={lineObj} />;
}

// ─── Electrical Wire Run ────────────────────────────────────

function WireRun({ from, to, color = "#eab308" }: { from: [number, number, number]; to: [number, number, number]; color?: string }) {
  const lineObj = useMemo(() => {
    const geom = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(...from),
      new THREE.Vector3(to[0], from[1], from[2]),
      new THREE.Vector3(to[0], to[1], to[2]),
    ]);
    const mat = new THREE.LineBasicMaterial({ color, linewidth: 1 });
    return new THREE.Line(geom, mat);
  }, [from, to, color]);

  return <primitive object={lineObj} />;
}

// ─── Wall Component ─────────────────────────────────────────

function Wall({
  start, end, height, thickness, color = "#8B7355",
  index, onClick, showMeasurements,
}: WallSegment & { index: number; onClick?: (index: number) => void; showMeasurements?: boolean }) {
  const [hovered, setHovered] = useState(false);
  const dx = end[0] - start[0];
  const dy = end[1] - start[1];
  const length = Math.sqrt(dx * dx + dy * dy);
  const angle = Math.atan2(dy, dx);
  const centerX = (start[0] + end[0]) / 2;
  const centerZ = (start[1] + end[1]) / 2;

  return (
    <group>
      <mesh
        position={[centerX, height / 2, centerZ]}
        rotation={[0, -angle, 0]}
        onClick={() => onClick?.(index)}
        onPointerOver={() => setHovered(true)}
        onPointerOut={() => setHovered(false)}
      >
        <boxGeometry args={[length, height, thickness]} />
        <meshStandardMaterial color={hovered ? "#FFD700" : color} transparent opacity={0.85} />
      </mesh>
      <lineSegments position={[centerX, height / 2, centerZ]} rotation={[0, -angle, 0]}>
        <edgesGeometry args={[new THREE.BoxGeometry(length, height, thickness)]} />
        <lineBasicMaterial color="#555" linewidth={1} />
      </lineSegments>
      {showMeasurements && (
        <Html position={[centerX, height + 0.3, centerZ]} center style={{
          fontSize: "10px", color: "#e2e8f0", background: "rgba(15,23,42,0.85)",
          padding: "2px 6px", borderRadius: "3px", whiteSpace: "nowrap",
          pointerEvents: "none", border: "1px solid rgba(255,255,255,0.1)", fontFamily: "monospace",
        }}>
          {(length * 3.281).toFixed(1)}′
        </Html>
      )}
    </group>
  );
}

// ─── Interactive Room ───────────────────────────────────────

function InteractiveRoom({
  position, name, area, isSelected, cost, onSelect,
}: RoomLabel & { isSelected: boolean; cost?: number; onSelect?: () => void }) {
  const [hovered, setHovered] = useState(false);
  return (
    <group>
      <mesh
        position={[position[0], 0.02, position[1]]}
        rotation={[-Math.PI / 2, 0, 0]}
        onClick={(e) => { e.stopPropagation(); onSelect?.(); }}
        onPointerOver={() => setHovered(true)}
        onPointerOut={() => setHovered(false)}
      >
        <planeGeometry args={[3, 3]} />
        <meshStandardMaterial
          color={isSelected ? "#3b82f6" : hovered ? "#475569" : "transparent"}
          transparent opacity={isSelected ? 0.3 : hovered ? 0.15 : 0}
        />
      </mesh>
      <Html position={[position[0], 0.15, position[1]]} center style={{
        fontSize: "11px", fontWeight: "bold",
        color: isSelected ? "#fff" : "#e2e8f0",
        background: isSelected ? "rgba(59,130,246,0.9)" : "rgba(15,23,42,0.85)",
        padding: "6px 10px", borderRadius: "6px",
        border: isSelected ? "1px solid rgba(96,165,250,0.5)" : "1px solid rgba(255,255,255,0.1)",
        pointerEvents: "auto", cursor: "pointer", textAlign: "center", minWidth: "80px", userSelect: "none",
      }} onClick={() => onSelect?.()}>
        <div style={{ marginBottom: "2px" }}>{name}</div>
        {area && <div style={{ fontSize: "9px", color: isSelected ? "rgba(255,255,255,0.8)" : "#94a3b8", fontWeight: "normal" }}>{area.toLocaleString()} SF</div>}
        {cost !== undefined && cost > 0 && <div style={{ fontSize: "9px", color: "#4ade80", fontWeight: "600", marginTop: "2px" }}>${cost.toLocaleString()}</div>}
      </Html>
    </group>
  );
}

// ─── Position line items in 3D space ────────────────────────

function positionLineItemsInRooms(
  lineItems: LineItem[],
  rooms: RoomLabel[]
): Array<{ item: LineItem; position: [number, number, number]; visual: TradeVisual }> {
  const placed: Array<{ item: LineItem; position: [number, number, number]; visual: TradeVisual }> = [];
  const roomItemCounts: Record<string, number> = {};

  for (const item of lineItems) {
    const visual = TRADE_VISUALS[item.category];
    if (!visual) continue;

    // Match item to a room by description
    let matchedRoom: RoomLabel | undefined;
    for (const room of rooms) {
      if (item.description.toLowerCase().includes(room.name.toLowerCase())) {
        matchedRoom = room;
        break;
      }
    }

    // Position within or near the matched room
    const roomKey = matchedRoom?.name || "__global__";
    const count = roomItemCounts[roomKey] || 0;
    roomItemCounts[roomKey] = count + 1;

    let baseX: number, baseZ: number;
    if (matchedRoom) {
      baseX = matchedRoom.position[0];
      baseZ = matchedRoom.position[1];
    } else {
      // Global items (HVAC, roofing, etc.) go along the top edge
      baseX = 7.5 + (count % 5) * 2 - 4;
      baseZ = -2;
    }

    // Spread items within the room area using a spiral pattern
    const angle = count * 1.2;
    const radius = 0.5 + count * 0.3;
    const offsetX = Math.cos(angle) * Math.min(radius, 1.2);
    const offsetZ = Math.sin(angle) * Math.min(radius, 1.2);

    placed.push({
      item,
      position: [baseX + offsetX, visual.yOffset, baseZ + offsetZ],
      visual,
    });
  }

  return placed;
}

// ─── Main Floor Plan 3D Viewer ──────────────────────────────

export function FloorPlan3DViewer({
  walls,
  rooms = [],
  title = "3D Floor Plan",
  showMeasurements: _showMeasurements = true,
  lineItems = [],
  onWallClick,
}: FloorPlan3DProps) {
  const [selectedRoom, setSelectedRoom] = useState<string | null>(null);
  const [selectedItem, setSelectedItem] = useState<string | null>(null);
  const [activeLayers, setActiveLayers] = useState<Set<string>>(
    new Set(LAYER_CONFIG.map((l) => l.id))
  );

  // Calculate per-room costs
  const roomCosts = useMemo(() => {
    const costs: Record<string, number> = {};
    for (const item of lineItems) {
      for (const room of rooms) {
        if (item.description.toLowerCase().includes(room.name.toLowerCase())) {
          costs[room.name] = (costs[room.name] || 0) + item.totalCost;
        }
      }
    }
    return costs;
  }, [lineItems, rooms]);

  // Position all line items in 3D
  const placedItems = useMemo(
    () => positionLineItemsInRooms(lineItems, rooms),
    [lineItems, rooms]
  );

  // Filter items by active layers
  const visibleItems = useMemo(() => {
    const activeCategories = new Set<string>();
    for (const layer of LAYER_CONFIG) {
      if (activeLayers.has(layer.id)) {
        for (const cat of layer.categories) activeCategories.add(cat);
      }
    }
    return placedItems.filter((p) => activeCategories.has(p.item.category));
  }, [placedItems, activeLayers]);

  // Selected item detail
  const selectedItemDetail = selectedItem
    ? lineItems.find((i) => i.id === selectedItem)
    : null;

  // Selected room items
  const selectedRoomItems = selectedRoom
    ? lineItems.filter((i) => i.description.toLowerCase().includes(selectedRoom.toLowerCase()))
    : [];
  const selectedRoomCost = selectedRoomItems.reduce((s, i) => s + i.totalCost, 0);

  // Cost breakdown by layer
  const layerCosts = useMemo(() => {
    const costs: Record<string, number> = {};
    for (const layer of LAYER_CONFIG) {
      let total = 0;
      for (const cat of layer.categories) {
        total += lineItems.filter((i) => i.category === cat).reduce((s, i) => s + i.totalCost, 0);
      }
      if (total > 0) costs[layer.id] = total;
    }
    return costs;
  }, [lineItems]);

  const toggleLayer = (id: string) => {
    const next = new Set(activeLayers);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setActiveLayers(next);
  };

  return (
    <div className="relative w-full h-full min-h-[500px] bg-slate-950 rounded-lg overflow-hidden">
      {/* Title Bar */}
      <div className="absolute top-0 left-0 right-0 z-10 bg-slate-900/90 backdrop-blur-sm px-4 py-2 border-b border-white/5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-lg">🏗️</span>
          <h3 className="font-semibold text-sm text-white">{title}</h3>
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-400">
          <span>{walls.length} walls</span>
          {rooms.length > 0 && <span>• {rooms.length} rooms</span>}
          <span>• {visibleItems.length}/{lineItems.length} items shown</span>
        </div>
      </div>

      {/* Layer Toggle Panel */}
      <div className="absolute top-12 left-3 z-10 bg-slate-900/95 backdrop-blur border border-white/10 rounded-lg p-2 space-y-0.5 max-h-[calc(100%-80px)] overflow-y-auto" style={{ width: "170px" }}>
        <div className="text-[9px] font-bold text-slate-500 uppercase tracking-widest px-1 mb-1">
          Layers / Trades
        </div>
        {LAYER_CONFIG.map((layer) => {
          const cost = layerCosts[layer.id];
          return (
            <button
              key={layer.id}
              onClick={() => toggleLayer(layer.id)}
              className={`flex items-center gap-1.5 text-[10px] px-2 py-1.5 rounded w-full text-left transition-all ${
                activeLayers.has(layer.id) ? "text-white bg-white/5 hover:bg-white/10" : "text-slate-600 line-through opacity-50"
              }`}
            >
              <span>{layer.icon}</span>
              <span className="flex-1">{layer.label}</span>
              {cost && (
                <span className="text-[9px] text-green-400/70 font-mono">
                  ${(cost / 1000).toFixed(0)}k
                </span>
              )}
            </button>
          );
        })}
        <div className="border-t border-white/5 pt-1 mt-1">
          <button
            onClick={() => setActiveLayers(new Set(LAYER_CONFIG.map((l) => l.id)))}
            className="text-[9px] text-blue-400 hover:text-blue-300 px-2 py-1 w-full text-left"
          >
            Show All
          </button>
          <button
            onClick={() => setActiveLayers(new Set(["walls", "grid"]))}
            className="text-[9px] text-blue-400 hover:text-blue-300 px-2 py-1 w-full text-left"
          >
            Structure Only
          </button>
        </div>
      </div>

      {/* Selected Room / Item Detail Panel */}
      {(selectedRoom || selectedItemDetail) && (
        <div className="absolute top-12 right-3 z-10 bg-slate-900/95 backdrop-blur border border-blue-500/20 rounded-lg p-3 min-w-[220px] max-w-[280px] max-h-[calc(100%-80px)] overflow-y-auto">
          {selectedItemDetail ? (
            <>
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs font-bold text-yellow-400 uppercase tracking-widest">
                  {TRADE_VISUALS[selectedItemDetail.category]?.icon} {selectedItemDetail.category}
                </h4>
                <button onClick={() => setSelectedItem(null)} className="text-slate-500 hover:text-white text-xs">✕</button>
              </div>
              <p className="text-sm text-white font-medium mb-2">{selectedItemDetail.description}</p>
              <div className="grid grid-cols-2 gap-2 text-[10px]">
                <div><span className="text-slate-500">Qty:</span> <span className="text-white">{selectedItemDetail.quantity} {selectedItemDetail.unit}</span></div>
                <div><span className="text-slate-500">Unit $:</span> <span className="text-white font-mono">${selectedItemDetail.unitCost.toLocaleString()}</span></div>
                <div><span className="text-slate-500">Total:</span> <span className="text-green-400 font-mono font-bold">${selectedItemDetail.totalCost.toLocaleString()}</span></div>
                <div><span className="text-slate-500">Conf:</span> <span className="text-white">{Math.round(selectedItemDetail.confidence * 100)}%</span></div>
              </div>
              {selectedItemDetail.notes && <p className="text-[10px] text-slate-400 mt-2 italic">{selectedItemDetail.notes}</p>}
            </>
          ) : selectedRoom ? (
            <>
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs font-bold text-blue-400 uppercase tracking-widest">{selectedRoom}</h4>
                <button onClick={() => setSelectedRoom(null)} className="text-slate-500 hover:text-white text-xs">✕</button>
              </div>
              <div className="text-lg font-bold text-white mb-2">${selectedRoomCost.toLocaleString()}</div>
              {selectedRoomItems.length > 0 ? (
                <div className="space-y-1">
                  {selectedRoomItems.map((item) => (
                    <button
                      key={item.id}
                      onClick={() => setSelectedItem(item.id)}
                      className="flex justify-between text-[10px] text-slate-400 hover:text-white w-full text-left py-0.5 hover:bg-white/5 rounded px-1 transition-colors"
                    >
                      <span className="truncate mr-2">
                        {TRADE_VISUALS[item.category]?.icon || "•"}{" "}
                        {item.description.replace(new RegExp(`${selectedRoom}\\s*[-–]\\s*`, "i"), "")}
                      </span>
                      <span className="text-slate-300 font-mono whitespace-nowrap">${item.totalCost.toLocaleString()}</span>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="text-[10px] text-slate-600">No line items matched</p>
              )}
            </>
          ) : null}
        </div>
      )}

      {/* 3D Canvas */}
      <Canvas
        camera={{ position: [15, 12, 15], fov: 50 }}
        style={{ background: "#0f172a" }}
        onClick={() => { setSelectedRoom(null); setSelectedItem(null); }}
      >
        <Suspense fallback={null}>
          <ambientLight intensity={0.6} />
          <directionalLight position={[10, 15, 10]} intensity={0.8} castShadow />
          <pointLight position={[-10, 10, -10]} intensity={0.3} />

          {/* Floor */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]} receiveShadow>
            <planeGeometry args={[50, 50]} />
            <meshStandardMaterial color="#1e293b" />
          </mesh>

          {/* Grid */}
          {activeLayers.has("grid") && (
            <Grid args={[50, 50]} cellSize={1} cellThickness={0.5} cellColor="#334155"
              sectionSize={5} sectionThickness={1} sectionColor="#475569" fadeDistance={30} position={[0, 0, 0]} />
          )}

          {/* Walls */}
          {activeLayers.has("walls") && walls.map((wall, i) => (
            <Wall key={i} {...wall} index={i} onClick={onWallClick} showMeasurements={activeLayers.has("measurements")} />
          ))}

          {/* Room Labels */}
          {activeLayers.has("rooms") && rooms.map((room, i) => (
            <InteractiveRoom key={i} {...room} isSelected={selectedRoom === room.name} cost={roomCosts[room.name]}
              onSelect={() => { setSelectedRoom(selectedRoom === room.name ? null : room.name); setSelectedItem(null); }} />
          ))}

          {/* Trade Elements — all line items rendered in 3D */}
          {visibleItems.map(({ item, position, visual }) => (
            <TradeElement key={item.id} item={item} position={position} visual={visual}
              isSelected={selectedItem === item.id} onSelect={() => setSelectedItem(selectedItem === item.id ? null : item.id)} />
          ))}

          {/* Plumbing pipe runs between bathroom/kitchen fixtures */}
          {activeLayers.has("mechanical") && rooms.filter(r => /kitchen|bath/i.test(r.name)).map((room, i) => (
            <PipeRun key={`pipe-${i}`}
              from={[room.position[0] - 0.5, 0, room.position[1]]}
              to={[room.position[0] + 0.5, 0, room.position[1] + 1]}
              color="#3b82f6"
            />
          ))}

          {/* Electrical wire runs from panel to rooms */}
          {activeLayers.has("electrical") && rooms.map((room, i) => (
            <WireRun key={`wire-${i}`}
              from={[0, 1.5, 0]}
              to={[room.position[0], 1.5, room.position[1]]}
              color="#eab308"
            />
          ))}

          <OrbitControls enablePan enableZoom enableRotate maxPolarAngle={Math.PI / 2.1} minDistance={5} maxDistance={40} />
        </Suspense>
      </Canvas>

      {/* Controls hint */}
      <div className="absolute bottom-2 right-2 text-xs text-slate-500 bg-slate-900/80 px-2 py-1 rounded border border-white/5">
        🖱️ Rotate • Scroll zoom • Shift+drag pan • Click items to see costs
      </div>

      {/* Legend */}
      <div className="absolute bottom-2 left-3 flex gap-2 flex-wrap">
        {Object.entries(TRADE_VISUALS).filter(([cat]) => lineItems.some(i => i.category === cat)).map(([cat, v]) => (
          <span key={cat} className="text-[9px] bg-slate-900/80 border border-white/5 rounded px-1.5 py-0.5 text-slate-400">
            {v.icon} {cat}
          </span>
        ))}
      </div>
    </div>
  );
}

// ─── Site Model Viewer ──────────────────────────────────────

export function SiteModel3DViewer({ modelUrl, title = "3D Site Model" }: SiteModel3DProps) {
  return (
    <div className="relative w-full h-[500px] bg-slate-950 rounded-lg overflow-hidden border border-white/5">
      <div className="absolute top-0 left-0 right-0 z-10 bg-slate-900/80 backdrop-blur-sm px-4 py-2 border-b border-white/5">
        <div className="flex items-center gap-2">
          <span className="text-lg">📸</span>
          <h3 className="font-semibold text-sm text-white">{title}</h3>
          <span className="text-xs text-slate-500 ml-auto">Reconstructed from photo</span>
        </div>
      </div>
      <Canvas camera={{ position: [5, 5, 5], fov: 50 }}>
        <Suspense fallback={<Html center><div className="text-white text-sm">Loading 3D model...</div></Html>}>
          <ambientLight intensity={0.5} />
          <directionalLight position={[5, 10, 5]} intensity={1} />
          {!modelUrl && (<mesh><sphereGeometry args={[2, 32, 32]} /><meshStandardMaterial color="#4a90d9" wireframe /></mesh>)}
          <OrbitControls autoRotate autoRotateSpeed={1} />
        </Suspense>
      </Canvas>
      <div className="absolute bottom-2 left-2 right-2 flex justify-between items-center">
        <div className="text-xs text-slate-500 bg-slate-900/60 px-2 py-1 rounded">🖱️ Drag to rotate • Scroll to zoom</div>
        {modelUrl && (<a href={modelUrl} download className="text-xs bg-blue-600 text-white px-3 py-1 rounded hover:bg-blue-700">⬇ Download .glb</a>)}
      </div>
    </div>
  );
}

// ─── Demo Data Generator ────────────────────────────────────

export function generateSampleHouse(): { walls: WallSegment[]; rooms: RoomLabel[] } {
  const t = 0.15;
  const h = 2.7;
  const walls: WallSegment[] = [
    { start: [0, 0], end: [15, 0], height: h, thickness: t, color: "#6B4226" },
    { start: [15, 0], end: [15, 10], height: h, thickness: t, color: "#6B4226" },
    { start: [15, 10], end: [0, 10], height: h, thickness: t, color: "#6B4226" },
    { start: [0, 10], end: [0, 0], height: h, thickness: t, color: "#6B4226" },
    { start: [6, 0], end: [6, 6], height: h, thickness: t * 0.8, color: "#A0896C" },
    { start: [6, 6], end: [10, 6], height: h, thickness: t * 0.8, color: "#A0896C" },
    { start: [10, 0], end: [10, 6], height: h, thickness: t * 0.8, color: "#A0896C" },
    { start: [0, 6], end: [6, 6], height: h, thickness: t * 0.8, color: "#A0896C" },
    { start: [10, 6], end: [15, 6], height: h, thickness: t * 0.8, color: "#A0896C" },
  ];
  const rooms: RoomLabel[] = [
    { position: [3, 3], name: "Living Room", area: 650 },
    { position: [8, 3], name: "Kitchen", area: 430 },
    { position: [12.5, 3], name: "Dining", area: 320 },
    { position: [3, 8], name: "Master Bed", area: 380 },
    { position: [8, 8], name: "Bedroom 2", area: 280 },
    { position: [12.5, 8], name: "Bedroom 3", area: 300 },
  ];
  return { walls, rooms };
}
