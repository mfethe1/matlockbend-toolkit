"use client";

import React, { useState, useMemo, useRef, useCallback } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Html, Environment, ContactShadows, Float, RoundedBox } from "@react-three/drei";
import * as THREE from "three";
import type { LineItem } from "@/types/estimate";

// ─── Category Visual Mapping ───────────────────────────────────────────

interface CategoryVisual {
  color: string;
  shape: "pipe" | "cylinder" | "box" | "slab" | "pile" | "panel";
  icon: string;
}

const CATEGORY_VISUALS: Record<string, CategoryVisual> = {
  // Civil / Sewer
  "Sewer": { color: "#3b82f6", shape: "pipe", icon: "🔵" },
  "Sanitary Sewer": { color: "#3b82f6", shape: "pipe", icon: "🔵" },
  "Storm Sewer": { color: "#06b6d4", shape: "pipe", icon: "🌊" },
  "Water": { color: "#0ea5e9", shape: "pipe", icon: "💧" },
  "Pipe": { color: "#3b82f6", shape: "pipe", icon: "🔵" },
  "Manhole": { color: "#6b7280", shape: "cylinder", icon: "⬛" },
  "Manholes": { color: "#6b7280", shape: "cylinder", icon: "⬛" },
  // Materials
  "Stone": { color: "#a3a3a3", shape: "pile", icon: "🪨" },
  "Aggregate": { color: "#a3a3a3", shape: "pile", icon: "🪨" },
  "Gravel": { color: "#d4d4d4", shape: "pile", icon: "🪨" },
  "Concrete": { color: "#9ca3af", shape: "slab", icon: "🧱" },
  "Asphalt": { color: "#374151", shape: "slab", icon: "🛣️" },
  "Paving": { color: "#4b5563", shape: "slab", icon: "🛣️" },
  // Residential
  "Framing": { color: "#92400e", shape: "box", icon: "🪵" },
  "Electrical": { color: "#eab308", shape: "box", icon: "⚡" },
  "Plumbing": { color: "#3b82f6", shape: "pipe", icon: "🔧" },
  "HVAC": { color: "#06b6d4", shape: "box", icon: "❄️" },
  "Roofing": { color: "#78716c", shape: "panel", icon: "🏠" },
  "Siding": { color: "#d4c5a9", shape: "panel", icon: "🧱" },
  "Flooring": { color: "#a3a3a3", shape: "slab", icon: "⬜" },
  "Drywall": { color: "#e5e7eb", shape: "panel", icon: "📐" },
  "Painting": { color: "#c084fc", shape: "panel", icon: "🎨" },
  "Doors": { color: "#7c3aed", shape: "box", icon: "🚪" },
  "Windows": { color: "#38bdf8", shape: "panel", icon: "🪟" },
  "Landscaping": { color: "#22c55e", shape: "pile", icon: "🌿" },
  "Grading": { color: "#854d0e", shape: "pile", icon: "🏔️" },
  "Earthwork": { color: "#854d0e", shape: "pile", icon: "🏔️" },
  "Demolition": { color: "#ef4444", shape: "box", icon: "💥" },
  "General": { color: "#6366f1", shape: "box", icon: "📦" },
  "Mobilization": { color: "#f59e0b", shape: "box", icon: "🚛" },
  "Erosion Control": { color: "#16a34a", shape: "panel", icon: "🌱" },
  "Traffic Control": { color: "#f97316", shape: "box", icon: "🚧" },
};

function getCategoryVisual(category: string): CategoryVisual {
  // Try exact match
  if (CATEGORY_VISUALS[category]) return CATEGORY_VISUALS[category];
  // Try partial match
  const lower = category.toLowerCase();
  for (const [key, val] of Object.entries(CATEGORY_VISUALS)) {
    if (lower.includes(key.toLowerCase()) || key.toLowerCase().includes(lower)) return val;
  }
  return { color: "#6366f1", shape: "box", icon: "📦" };
}

// ─── Format Helpers ────────────────────────────────────────────────────

function formatCurrency(n: number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
}

// ─── 3D Material Object ───────────────────────────────────────────────

interface MaterialObjectProps {
  item: LineItem;
  position: [number, number, number];
  scale: number;
  visual: CategoryVisual;
  onClick: (item: LineItem) => void;
  isSelected: boolean;
}

function MaterialObject({ item, position, scale, visual, onClick, isSelected }: MaterialObjectProps) {
  const meshRef = useRef<THREE.Mesh>(null);
  const [hovered, setHovered] = useState(false);

  useFrame(() => {
    if (meshRef.current) {
      const targetScale = hovered ? scale * 1.1 : scale;
      meshRef.current.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.1);
    }
  });

  const color = new THREE.Color(visual.color);
  if (hovered) color.multiplyScalar(1.3);
  if (isSelected) color.multiplyScalar(1.5);

  const geometry = useMemo(() => {
    switch (visual.shape) {
      case "pipe":
        return <cylinderGeometry args={[0.3, 0.3, 2, 16]} />;
      case "cylinder":
        return <cylinderGeometry args={[0.6, 0.6, 1.5, 16]} />;
      case "slab":
        return <boxGeometry args={[2, 0.3, 1.5]} />;
      case "pile":
        return <coneGeometry args={[1, 1.2, 8]} />;
      case "panel":
        return <boxGeometry args={[2, 1.5, 0.1]} />;
      case "box":
      default:
        return <boxGeometry args={[1, 1, 1]} />;
    }
  }, [visual.shape]);

  return (
    <group position={position}>
      <mesh
        ref={meshRef}
        onClick={(e) => { e.stopPropagation(); onClick(item); }}
        onPointerOver={(e) => { e.stopPropagation(); setHovered(true); document.body.style.cursor = "pointer"; }}
        onPointerOut={() => { setHovered(false); document.body.style.cursor = "default"; }}
        castShadow
        receiveShadow
        rotation={visual.shape === "pipe" ? [0, 0, Math.PI / 2] : [0, 0, 0]}
      >
        {geometry}
        <meshStandardMaterial
          color={color}
          roughness={0.4}
          metalness={0.1}
          emissive={isSelected ? visual.color : "#000000"}
          emissiveIntensity={isSelected ? 0.3 : 0}
        />
      </mesh>

      {/* Selection indicator */}
      {isSelected && (
        <Html center distanceFactor={10} style={{ pointerEvents: "none" }}>
          <div className="bg-slate-900/95 backdrop-blur-sm border border-blue-500/50 rounded-lg p-3 text-white text-xs whitespace-nowrap shadow-xl min-w-[200px]">
            <p className="font-bold text-blue-400 mb-1">{item.category}</p>
            <p className="text-slate-200">{item.description}</p>
            <div className="mt-2 pt-2 border-t border-slate-700 space-y-1">
              <div className="flex justify-between">
                <span className="text-slate-400">Quantity:</span>
                <span className="font-mono">{item.quantity.toLocaleString()} {item.unit}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Unit Cost:</span>
                <span className="font-mono">{formatCurrency(item.unitCost)}</span>
              </div>
              <div className="flex justify-between font-bold text-blue-400">
                <span>Total:</span>
                <span className="font-mono">{formatCurrency(item.totalCost)}</span>
              </div>
            </div>
          </div>
        </Html>
      )}
    </group>
  );
}

// ─── Scene Layout Engine ──────────────────────────────────────────────

interface CategoryGroup {
  category: string;
  visual: CategoryVisual;
  items: LineItem[];
  totalCost: number;
}

function computeWarehouseLayout(groups: CategoryGroup[]): Map<string, [number, number, number][]> {
  const positions = new Map<string, [number, number, number][]>();
  let rowZ = 0;

  for (const group of groups) {
    const itemPositions: [number, number, number][] = [];
    const cols = Math.ceil(Math.sqrt(group.items.length));
    
    group.items.forEach((_, idx) => {
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      itemPositions.push([col * 3 - (cols * 1.5), 0, rowZ + row * 3]);
    });
    
    positions.set(group.category, itemPositions);
    rowZ += (Math.ceil(group.items.length / cols)) * 3 + 4;
  }

  return positions;
}

// ─── Ground Plane ─────────────────────────────────────────────────────

function Ground() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.5, 0]} receiveShadow>
      <planeGeometry args={[200, 200]} />
      <meshStandardMaterial color="#1e293b" roughness={0.9} />
    </mesh>
  );
}

// ─── Category Label ───────────────────────────────────────────────────

function CategoryLabel({ text, position, icon, cost }: { text: string; position: [number, number, number]; icon: string; cost: number }) {
  return (
    <Html position={position} center distanceFactor={15} style={{ pointerEvents: "none" }}>
      <div className="bg-slate-800/80 backdrop-blur-sm rounded-lg px-3 py-1.5 border border-slate-700 whitespace-nowrap">
        <span className="text-sm font-bold text-white">{icon} {text}</span>
        <span className="text-xs text-blue-400 ml-2">{formatCurrency(cost)}</span>
      </div>
    </Html>
  );
}

// ─── Main Scene ───────────────────────────────────────────────────────

function BOMScene({ groups, selectedItem, onSelect, visibleCategories }: {
  groups: CategoryGroup[];
  selectedItem: LineItem | null;
  onSelect: (item: LineItem | null) => void;
  visibleCategories: Set<string>;
}) {
  const visibleGroups = groups.filter(g => visibleCategories.has(g.category));
  const layout = useMemo(() => computeWarehouseLayout(visibleGroups), [visibleGroups]);

  // Compute scale based on total cost (bigger cost = bigger object)
  const maxCost = Math.max(...visibleGroups.flatMap(g => g.items.map(i => i.totalCost)), 1);

  return (
    <>
      <ambientLight intensity={0.4} />
      <directionalLight position={[10, 20, 10]} intensity={1} castShadow shadow-mapSize={2048} />
      <directionalLight position={[-5, 10, -5]} intensity={0.3} />

      <Ground />
      <ContactShadows position={[0, -0.49, 0]} opacity={0.4} scale={100} blur={2} />
      
      {visibleGroups.map((group) => {
        const positions = layout.get(group.category) || [];
        return (
          <group key={group.category}>
            {/* Category label */}
            {positions.length > 0 && (
              <CategoryLabel
                text={group.category}
                position={[positions[0][0] - 3, 3, positions[0][2]]}
                icon={group.visual.icon}
                cost={group.totalCost}
              />
            )}
            
            {group.items.map((item, idx) => {
              const pos = positions[idx];
              if (!pos) return null;
              const scale = 0.5 + (item.totalCost / maxCost) * 1.5;
              return (
                <MaterialObject
                  key={item.id || `${group.category}-${idx}`}
                  item={item}
                  position={pos}
                  scale={scale}
                  visual={group.visual}
                  onClick={(i) => onSelect(selectedItem?.id === i.id ? null : i)}
                  isSelected={selectedItem?.id === item.id}
                />
              );
            })}
          </group>
        );
      })}

      <OrbitControls
        makeDefault
        minPolarAngle={0.2}
        maxPolarAngle={Math.PI / 2.1}
        minDistance={5}
        maxDistance={150}
        target={[0, 0, 20]}
        enableDamping
        dampingFactor={0.05}
        touches={{ ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN }}
      />
      <Environment preset="city" />
    </>
  );
}

// ─── Exported Component ───────────────────────────────────────────────

export function BOM3DViewer({ lineItems, projectName }: { lineItems: LineItem[]; projectName: string }) {
  const [selectedItem, setSelectedItem] = useState<LineItem | null>(null);
  const [visibleCategories, setVisibleCategories] = useState<Set<string>>(new Set());

  // Group items by category
  const groups: CategoryGroup[] = useMemo(() => {
    const map = new Map<string, LineItem[]>();
    for (const item of lineItems) {
      const cat = item.category || "General";
      if (!map.has(cat)) map.set(cat, []);
      map.get(cat)!.push(item);
    }
    const result = Array.from(map.entries())
      .map(([category, items]) => ({
        category,
        visual: getCategoryVisual(category),
        items: items.sort((a, b) => b.totalCost - a.totalCost),
        totalCost: items.reduce((sum, i) => sum + (i.totalCost || 0), 0),
      }))
      .sort((a, b) => b.totalCost - a.totalCost);

    // Initialize visible categories
    if (visibleCategories.size === 0) {
      setVisibleCategories(new Set(result.map(g => g.category)));
    }
    return result;
  }, [lineItems]);

  const totalCost = groups.reduce((sum, g) => sum + g.totalCost, 0);
  const visibleCost = groups
    .filter(g => visibleCategories.has(g.category))
    .reduce((sum, g) => sum + g.totalCost, 0);

  const toggleCategory = useCallback((cat: string) => {
    setVisibleCategories(prev => {
      const next = new Set(prev);
      if (next.has(cat)) next.delete(cat);
      else next.add(cat);
      return next;
    });
  }, []);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-bold text-white">🧊 3D Bill of Materials</h3>
          <p className="text-sm text-slate-400">
            {lineItems.length} items • {groups.length} categories • {formatCurrency(totalCost)} total
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs text-slate-400">Visible</p>
          <p className="text-lg font-bold text-blue-400">{formatCurrency(visibleCost)}</p>
        </div>
      </div>

      {/* 3D Canvas */}
      <div className="h-[400px] sm:h-[500px] md:h-[600px] bg-slate-900 rounded-xl border border-slate-800 overflow-hidden relative touch-none">
        <Canvas
          shadows
          camera={{ position: [15, 20, 30], fov: 50 }}
          gl={{ antialias: true, alpha: false }}
          onCreated={({ gl }) => {
            gl.setClearColor("#0f172a");
            gl.toneMapping = THREE.ACESFilmicToneMapping;
            gl.toneMappingExposure = 1.2;
          }}
        >
          <BOMScene
            groups={groups}
            selectedItem={selectedItem}
            onSelect={setSelectedItem}
            visibleCategories={visibleCategories}
          />
        </Canvas>

        {/* Controls hint */}
        <div className="absolute bottom-3 left-3 text-xs text-slate-500 bg-slate-900/80 rounded px-2 py-1">
          🖱️ Orbit • Scroll to zoom • Pinch on mobile • Click items for details
        </div>
      </div>

      {/* Mobile tip */}
      <div className="sm:hidden p-3 bg-slate-900/50 rounded-lg border border-slate-800 text-xs text-slate-500">
        💡 Two fingers to rotate/zoom. Tap materials to see cost details.
      </div>

      {/* Category Legend / Filters */}
      <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-800">
        <div className="flex items-center justify-between mb-3">
          <h4 className="text-sm font-semibold text-white">Categories</h4>
          <div className="flex gap-2 text-xs">
            <button
              onClick={() => setVisibleCategories(new Set(groups.map(g => g.category)))}
              className="text-blue-400 hover:text-blue-300"
            >
              Show All
            </button>
            <span className="text-slate-600">|</span>
            <button
              onClick={() => setVisibleCategories(new Set())}
              className="text-blue-400 hover:text-blue-300"
            >
              Hide All
            </button>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {groups.map((group) => {
            const isVisible = visibleCategories.has(group.category);
            return (
              <button
                key={group.category}
                onClick={() => toggleCategory(group.category)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  isVisible
                    ? "bg-slate-800 text-white border border-slate-600"
                    : "bg-slate-900 text-slate-500 border border-slate-800 opacity-60"
                }`}
              >
                <span
                  className="w-3 h-3 rounded-full flex-shrink-0"
                  style={{ backgroundColor: isVisible ? group.visual.color : "#374151" }}
                />
                {group.visual.icon} {group.category}
                <span className="text-slate-400 ml-1">({group.items.length})</span>
                <span className={isVisible ? "text-blue-400" : "text-slate-600"}>
                  {formatCurrency(group.totalCost)}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
