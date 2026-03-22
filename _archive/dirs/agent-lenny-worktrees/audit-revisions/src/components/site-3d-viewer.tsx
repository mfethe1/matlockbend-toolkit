"use client";

import React, { useMemo, useState, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Grid, OrbitControls, Text, Html, ContactShadows, Environment } from "@react-three/drei";
import * as THREE from "three";

interface LineItem {
  id: string;
  description: string;
  quantity: number;
  unit: string;
  unitCost: number;
  totalCost: number;
  category?: string;
}

interface SiteSceneProps {
  lineItems: LineItem[];
  projectName: string;
  projectType?: "civil" | "residential" | "commercial";
  rooms?: any[];
}

function formatCurrency(n: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(n);
}

// ─── Pipe Network Layout Engine ──────────────────────────────────────
// Generates realistic pipe network geometry from line items

interface PipeSegment {
  id: string;
  label: string;
  start: [number, number, number];
  end: [number, number, number];
  diameter: number; // inches
  depth: number; // feet below grade
  color: string;
  cost: number;
  type: "main" | "branch" | "lateral" | "storm";
}

interface ManholeNode {
  id: string;
  label: string;
  position: [number, number, number];
  rimElev: number;
  depth: number;
  diameter: number; // feet
  cost: number;
}

interface SiteObject {
  id: string;
  label: string;
  type: "pipe" | "manhole" | "excavation" | "material" | "equipment" | "erosion" | "general";
  position: [number, number, number];
  dimensions: { length: number; width: number; height: number };
  color: string;
  cost: number;
  quantity: number;
  unit: string;
  description: string;
}

function parsePipeSize(desc: string): number {
  const match = desc.match(/(\d+)[- ]?(?:inch|in|")/i);
  return match ? parseInt(match[1]) : 8;
}

function classifyItem(desc: string): string {
  const d = desc.toLowerCase();
  // Interior/non-infrastructure items should never match as pipe/infrastructure
  if (/vinyl|drywall|paint|carpet|tile|cabinet|door|window|roof|hvac|plumb|framing|insulation|finish/i.test(d)) return "material";
  if (d.includes("manhole") || /\bmh[- ]\d/i.test(d) || d.includes("junction box")) return "manhole";
  if (d.includes("catch basin") || d.includes("inlet") || d.includes("storm") && d.includes("structure")) return "storm_structure";
  if (d.includes("pipe") || d.includes("sewer") || (d.includes("main") && (d.includes("water") || d.includes("force"))) || d.includes("pvc") || d.includes("dip") || d.includes("rcp") || d.includes("hdpe") || d.includes("sdr")) return "pipe";
  if (d.includes("lateral") || (d.includes("service") && (d.includes("connection") || d.includes("tap") || d.includes("line")))) return "lateral";
  if (d.includes("storm") || d.includes("drain")) return "storm";
  if (d.includes("hydrant") || d.includes("valve") || d.includes("meter") || d.includes("fitting")) return "fitting";
  if (d.includes("trench") || d.includes("excavat") || d.includes("backfill") || d.includes("dewater")) return "excavation";
  if (d.includes("erosion") || d.includes("silt") || d.includes("seed") || d.includes("mulch")) return "erosion";
  if (d.includes("cctv") || d.includes("inspect") || d.includes("test")) return "equipment";
  if (d.includes("mobil") || d.includes("bond") || d.includes("insurance") || d.includes("contingency")) return "general";
  if (d.includes("pav") || d.includes("asphalt") || d.includes("concrete") || d.includes("curb") || d.includes("sidewalk")) return "paving";
  if (d.includes("grading") || d.includes("subgrade") || d.includes("compaction")) return "grading";
  return "material";
}

// Classify a project's line items to determine the best 3D visualization mode
function detectProjectMode(lineItems: LineItem[]): "pipe_network" | "site_plan" | "mixed" {
  let infraCount = 0;
  let interiorCount = 0;
  for (const item of lineItems) {
    const t = classifyItem(item.description);
    if (t === "pipe" || t === "lateral" || t === "manhole" || t === "storm" || t === "storm_structure" || t === "fitting") infraCount++;
    if (t === "material") interiorCount++;
  }
  if (infraCount >= 3) return infraCount > interiorCount * 0.3 ? "pipe_network" : "mixed";
  return "site_plan";
}

// Extract site plan sections from item descriptions (for IHCW-type projects)
interface SitePlanArea {
  id: string;
  name: string;
  type: "pond" | "residential" | "amenity" | "trail" | "open_space" | "road" | "other";
  items: LineItem[];
  totalCost: number;
  position: [number, number, number];
  dimensions: { length: number; width: number; height: number };
  color: string;
}

function buildSitePlan(lineItems: LineItem[]): {
  areas: SitePlanArea[];
  bounds: { minX: number; maxX: number; minZ: number; maxZ: number };
} {
  // Group items by section name (extracted from "Section Name (Doc N) - Item" pattern)
  const sections: Record<string, LineItem[]> = {};
  for (const item of lineItems) {
    const desc = item.description || "";
    const parts = desc.split(" - ");
    const section = parts.length > 1 ? parts[0].replace(/\s*\(Doc \d+\)\s*/g, "").trim() : "General";
    sections[section] = sections[section] || [];
    sections[section].push(item);
  }

  const areas: SitePlanArea[] = [];
  let cursorX = 0;
  let cursorZ = 0;
  let rowMaxD = 0;
  const maxRowWidth = 500;
  let idx = 0;

  // Sort sections by cost (largest first for better layout)
  const sortedSections = Object.entries(sections).sort((a, b) => {
    const costA = a[1].reduce((s, i) => s + (i.totalCost || 0), 0);
    const costB = b[1].reduce((s, i) => s + (i.totalCost || 0), 0);
    return costB - costA;
  });

  for (const [name, items] of sortedSections) {
    const totalCost = items.reduce((s, i) => s + (i.totalCost || 0), 0);
    const nameLower = name.toLowerCase();

    // Determine type and visual properties
    let type: SitePlanArea["type"] = "other";
    let color = "#64748b";
    let baseSize = Math.sqrt(totalCost / 100) * 0.5; // Cost-proportional sizing
    baseSize = Math.max(20, Math.min(120, baseSize));

    if (/pond\s*[a-z]/i.test(nameLower) || nameLower.includes("detention") || nameLower.includes("retention")) {
      type = "pond";
      color = "#0ea5e9"; // sky blue for water
    } else if (nameLower.includes("residential") || nameLower.includes("lot")) {
      type = "residential";
      color = "#f59e0b"; // amber for residential
      baseSize *= 1.3;
    } else if (nameLower.includes("amenity") || nameLower.includes("recreation") || nameLower.includes("clubhouse")) {
      type = "amenity";
      color = "#8b5cf6"; // purple for amenity
    } else if (nameLower.includes("trail") || nameLower.includes("path") || nameLower.includes("walk")) {
      type = "trail";
      color = "#22c55e"; // green for trails
    } else if (nameLower.includes("open space") || nameLower.includes("buffer") || nameLower.includes("stream")) {
      type = "open_space";
      color = "#16a34a"; // darker green
    } else if (nameLower.includes("road") || nameLower.includes("street") || nameLower.includes("drive")) {
      type = "road";
      color = "#6b7280"; // gray for roads
    }

    // Calculate dimensions based on type
    let w = baseSize;
    let d = baseSize;
    const h = type === "pond" ? 1 : type === "road" ? 0.3 : type === "trail" ? 0.2 : 3;
    if (type === "pond") {
      // Ponds are rounder
      w = baseSize * 1.2;
      d = baseSize * 0.9;
    } else if (type === "trail") {
      // Trails are long and narrow
      w = baseSize * 2.5;
      d = baseSize * 0.3;
    } else if (type === "road") {
      w = baseSize * 3;
      d = baseSize * 0.4;
    }

    // Grid layout
    if (cursorX + w > maxRowWidth && cursorX > 0) {
      cursorZ += rowMaxD + 15;
      cursorX = 0;
      rowMaxD = 0;
    }

    areas.push({
      id: `area-${idx++}`,
      name,
      type,
      items,
      totalCost,
      position: [cursorX + w / 2, h / 2, cursorZ + d / 2],
      dimensions: { length: w, width: d, height: h },
      color,
    });

    cursorX += w + 10;
    rowMaxD = Math.max(rowMaxD, d);
  }

  const allX = areas.map(a => a.position[0] + a.dimensions.length / 2);
  const allZ = areas.map(a => a.position[2] + a.dimensions.width / 2);

  return {
    areas,
    bounds: {
      minX: -20,
      maxX: Math.max(...allX, 100) + 20,
      minZ: -20,
      maxZ: Math.max(...allZ, 100) + 20,
    },
  };
}

// ─── 3D Site Plan Area Component ──────────────────────────────────────
function SitePlanArea3D({ area, selected, onClick }: { area: SitePlanArea; selected: boolean; onClick: () => void }) {
  const color = new THREE.Color(area.color);
  if (selected) color.multiplyScalar(1.4);

  return (
    <group position={area.position}>
      {area.type === "pond" ? (
        <>
          {/* Water surface */}
          <mesh onClick={(e) => { e.stopPropagation(); onClick(); }} receiveShadow>
            <cylinderGeometry args={[area.dimensions.length / 2, area.dimensions.width / 2, area.dimensions.height, 32]} />
            <meshStandardMaterial color={color} transparent opacity={0.6} roughness={0.1} metalness={0.3} />
          </mesh>
          {/* Bank/shore */}
          <mesh position={[0, -0.3, 0]}>
            <cylinderGeometry args={[area.dimensions.length / 2 + 2, area.dimensions.width / 2 + 2, 0.5, 32]} />
            <meshStandardMaterial color="#4a7c59" roughness={0.9} />
          </mesh>
        </>
      ) : (
        <mesh onClick={(e) => { e.stopPropagation(); onClick(); }} castShadow receiveShadow>
          <boxGeometry args={[area.dimensions.length, area.dimensions.height, area.dimensions.width]} />
          <meshStandardMaterial
            color={color}
            transparent
            opacity={area.type === "open_space" || area.type === "trail" ? 0.5 : 0.8}
            roughness={0.6}
            metalness={area.type === "amenity" ? 0.2 : 0.05}
          />
        </mesh>
      )}
      {/* Label */}
      <Text
        position={[0, area.dimensions.height + 2, 0]}
        fontSize={Math.max(1.5, area.dimensions.length / 10)}
        color="white"
        anchorX="center"
        outlineWidth={0.05}
        outlineColor="#000000"
        maxWidth={area.dimensions.length * 1.5}
      >
        {area.name}
      </Text>
      {/* Type indicator */}
      <Text
        position={[0, area.dimensions.height + 0.5, 0]}
        fontSize={1}
        color="#94a3b8"
        anchorX="center"
      >
        {area.type === "pond" ? "💧" : area.type === "residential" ? "🏠" : area.type === "amenity" ? "⭐" : area.type === "trail" ? "🌿" : area.type === "open_space" ? "🌳" : area.type === "road" ? "🛣️" : "📦"}
      </Text>
      {selected && (
        <Html position={[0, area.dimensions.height + 5, 0]} center distanceFactor={10} style={{ pointerEvents: "none" }}>
          <div className="bg-slate-900/95 backdrop-blur-sm border border-blue-500/50 rounded-lg p-3 text-white text-xs whitespace-nowrap shadow-xl max-w-[200px]">
            <p className="font-bold text-blue-400">{area.name}</p>
            <p className="text-slate-300 mt-1">{area.items.length} items · {area.type}</p>
            <p className="text-blue-400 font-mono mt-1">{formatCurrency(area.totalCost)}</p>
          </div>
        </Html>
      )}
    </group>
  );
}

function buildPipeNetwork(lineItems: LineItem[]): {
  pipes: PipeSegment[];
  manholes: ManholeNode[];
  objects: SiteObject[];
  bounds: { minX: number; maxX: number; minZ: number; maxZ: number };
} {
  const pipes: PipeSegment[] = [];
  const manholes: ManholeNode[] = [];
  const objects: SiteObject[] = [];
  let objIdx = 0;

  // Separate items by type
  const pipeItems = lineItems.filter(i => {
    const t = classifyItem(i.description);
    return t === "pipe" || t === "lateral";
  });
  const manholeItems = lineItems.filter(i => classifyItem(i.description) === "manhole");
  const otherItems = lineItems.filter(i => {
    const t = classifyItem(i.description);
    return t !== "pipe" && t !== "lateral" && t !== "manhole";
  });

  // Total pipe length for scale
  const totalPipeLF = pipeItems.reduce((sum, i) => {
    return sum + (i.unit === "LF" || i.unit === "lf" ? i.quantity : 0);
  }, 0);

  // Scale factor: fit within 500ft scene width
  const scaleFactor = totalPipeLF > 0 ? Math.min(1, 400 / totalPipeLF) : 1;

  // Lay out main pipe segments along a realistic path
  let cursorX = 20;
  const cursorZ = 150; // center Z
  let branchIdx = 0;

  for (const item of pipeItems) {
    const pipeSize = parsePipeSize(item.description);
    const length = item.unit === "LF" || item.unit === "lf" ? item.quantity * scaleFactor : 50;
    const isLateral = classifyItem(item.description) === "lateral";
    const isBranch = item.description.toLowerCase().includes("branch");
    const depth = item.description.match(/(\d+\.?\d*)\s*vf/i) ?
      parseFloat(item.description.match(/(\d+\.?\d*)\s*vf/i)![1]) : 8;

    if (isLateral) {
      // Laterals fan out perpendicular to main line
      const count = Math.min(item.quantity, 20);
      const spacing = Math.max(15, (cursorX - 20) / count);
      for (let l = 0; l < count; l++) {
        const lx = 20 + l * spacing;
        const lDir = l % 2 === 0 ? 1 : -1;
        pipes.push({
          id: `lateral-${objIdx++}`,
          label: `Service Lateral #${l + 1}`,
          start: [lx, -depth * scaleFactor, cursorZ],
          end: [lx, -depth * scaleFactor, cursorZ + lDir * 30],
          diameter: 4,
          depth,
          color: "#f59e0b",
          cost: item.totalCost / count,
          type: "lateral",
        });
      }
    } else if (isBranch) {
      // Branch lines go at angles from the main line
      branchIdx++;
      const angle = (branchIdx % 2 === 0 ? 1 : -1) * (30 + branchIdx * 15);
      const startX = cursorX * 0.5;
      const endX = startX + length * Math.cos(angle * Math.PI / 180);
      const endZ = cursorZ + length * Math.sin(angle * Math.PI / 180);

      pipes.push({
        id: `branch-${objIdx++}`,
        label: item.description.slice(0, 50),
        start: [startX, -depth * scaleFactor, cursorZ],
        end: [endX, -depth * scaleFactor, endZ],
        diameter: pipeSize,
        depth,
        color: "#60a5fa",
        cost: item.totalCost,
        type: "branch",
      });
    } else {
      // Main line segment
      pipes.push({
        id: `pipe-${objIdx++}`,
        label: item.description.slice(0, 50),
        start: [cursorX, -depth * scaleFactor, cursorZ],
        end: [cursorX + length, -depth * scaleFactor, cursorZ],
        diameter: pipeSize,
        depth,
        color: "#3b82f6",
        cost: item.totalCost,
        type: "main",
      });
      cursorX += length;
    }
  }

  // Place manholes along the main line
  const totalManholes = manholeItems.reduce((sum, i) => sum + Math.min(i.quantity, 30), 0);
  const mhSpacing = totalManholes > 0 ? (cursorX - 20) / totalManholes : 100;

  let mhIdx = 0;
  for (const item of manholeItems) {
    const count = Math.min(item.quantity, 30);
    for (let m = 0; m < count; m++) {
      const mhX = 20 + (mhIdx + 0.5) * mhSpacing;
      const depth = item.description.match(/(\d+\.?\d*)\s*vf/i) ?
        parseFloat(item.description.match(/(\d+\.?\d*)\s*vf/i)![1]) : 8;
      manholes.push({
        id: `mh-${mhIdx}`,
        label: `MH-${mhIdx + 1}`,
        position: [mhX, 0, cursorZ],
        rimElev: 0,
        depth,
        diameter: 4,
        cost: item.unitCost || item.totalCost / count,
      });
      mhIdx++;
    }
  }

  // Other items placed as material stacks
  let matX = 20;
  const matZ = cursorZ + 80;
  for (const item of otherItems) {
    const type = classifyItem(item.description);
    const colors: Record<string, string> = {
      excavation: "#92400e",
      erosion: "#22c55e",
      equipment: "#f97316",
      storm: "#8b5cf6",
      general: "#f59e0b",
      material: "#64748b",
    };
    objects.push({
      id: `obj-${objIdx++}`,
      label: item.description.slice(0, 40),
      type: type as SiteObject["type"],
      position: [matX, 0, matZ],
      dimensions: { length: 10, width: 8, height: 4 },
      color: colors[type] || "#64748b",
      cost: item.totalCost,
      quantity: item.quantity,
      unit: item.unit,
      description: item.description,
    });
    matX += 20;
  }

  const allX = [
    ...pipes.flatMap(p => [p.start[0], p.end[0]]),
    ...manholes.map(m => m.position[0]),
    ...objects.map(o => o.position[0]),
  ];
  const allZ = [
    ...pipes.flatMap(p => [p.start[2], p.end[2]]),
    ...manholes.map(m => m.position[2]),
    ...objects.map(o => o.position[2]),
  ];

  return {
    pipes,
    manholes,
    objects,
    bounds: {
      minX: Math.min(...allX, 0) - 20,
      maxX: Math.max(...allX, 100) + 20,
      minZ: Math.min(...allZ, 0) - 20,
      maxZ: Math.max(...allZ, 200) + 20,
    },
  };
}

// ─── Rooms Layout (for subdivision lots) ─────────────────────────────

interface LayoutObject {
  id: string;
  name: string;
  x: number;
  z: number;
  w: number;
  d: number;
  polygon?: [number, number][];
  cost: number;
  color: string;
}

function buildRoomsLayout(lineItems: LineItem[], rooms: any[]) {
  const objects: LayoutObject[] = [];
  let cursorX = 0;
  let cursorZ = 0;
  let rowMaxDepth = 0;
  const maxRowWidth = Math.min(200, Math.ceil(Math.sqrt(rooms.length)) * 25);

  for (let i = 0; i < rooms.length; i++) {
    const room = rooms[i];
    const area = room.area || 100;
    const width = Math.ceil(Math.sqrt(area * 1.2));
    const depth = Math.ceil(area / width);

    if (cursorX + width > maxRowWidth && cursorX > 0) {
      cursorZ += rowMaxDepth + 5;
      cursorX = 0;
      rowMaxDepth = 0;
    }

    objects.push({
      id: room.id || `room-${i}`,
      name: room.name,
      x: room.x !== undefined ? room.x : cursorX,
      z: room.z !== undefined ? room.z : cursorZ,
      w: room.w || width,
      d: room.d || depth,
      polygon: room.polygon,
      cost: 0,
      color: "#3b82f6",
    });

    cursorX += width + 5;
    rowMaxDepth = Math.max(rowMaxDepth, depth);
  }

  const maxX = Math.max(...objects.map(o => o.x + o.w), 100);
  const maxZ = Math.max(...objects.map(o => o.z + o.d), 100);
  return { objects, width: maxX + 20, height: maxZ + 20 };
}

// ─── 3D Pipe Component ────────────────────────────────────────────────

function Pipe3D({ pipe, selected, onClick }: { pipe: PipeSegment; selected: boolean; onClick: () => void }) {
  const ref = useRef<THREE.Mesh>(null);
  
  const { position, rotation, length } = useMemo(() => {
    const dx = pipe.end[0] - pipe.start[0];
    const dy = pipe.end[1] - pipe.start[1];
    const dz = pipe.end[2] - pipe.start[2];
    const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
    const mid: [number, number, number] = [
      (pipe.start[0] + pipe.end[0]) / 2,
      (pipe.start[1] + pipe.end[1]) / 2,
      (pipe.start[2] + pipe.end[2]) / 2,
    ];
    const rot = new THREE.Euler(0, 0, 0);
    rot.y = Math.atan2(dz, dx);
    rot.z = Math.atan2(dy, Math.sqrt(dx * dx + dz * dz));
    return { position: mid, rotation: rot, length: len };
  }, [pipe]);

  const radius = (pipe.diameter / 12) * 0.5; // inches to feet, then half

  return (
    <group>
      <mesh
        ref={ref}
        position={position}
        rotation={[Math.PI / 2, rotation.y + Math.PI / 2, 0]}
        onClick={(e) => { e.stopPropagation(); onClick(); }}
      >
        <cylinderGeometry args={[radius, radius, length, 16, 1, true]} />
        <meshStandardMaterial
          color={selected ? "#60a5fa" : pipe.color}
          side={THREE.DoubleSide}
          transparent
          opacity={0.85}
          roughness={0.3}
          metalness={0.1}
        />
      </mesh>
      {selected && (
        <Html position={position} center distanceFactor={10} style={{ pointerEvents: "none" }}>
          <div className="bg-slate-900/95 backdrop-blur-sm border border-blue-500/50 rounded-lg p-3 text-white text-xs whitespace-nowrap shadow-xl">
            <p className="font-bold text-blue-400">{pipe.label}</p>
            <p className="text-slate-300 mt-1">{pipe.diameter}" {pipe.type} · {Math.round(length)}ft</p>
            <p className="text-blue-400 font-mono mt-1">{formatCurrency(pipe.cost)}</p>
          </div>
        </Html>
      )}
    </group>
  );
}

// ─── 3D Manhole Component ─────────────────────────────────────────────

function Manhole3D({ mh, selected, onClick }: { mh: ManholeNode; selected: boolean; onClick: () => void }) {
  return (
    <group position={mh.position}>
      {/* Manhole barrel (underground portion) */}
      <mesh position={[0, -mh.depth * 0.3, 0]} onClick={(e) => { e.stopPropagation(); onClick(); }}>
        <cylinderGeometry args={[2, 2, mh.depth * 0.6, 16]} />
        <meshStandardMaterial color={selected ? "#93c5fd" : "#6b7280"} roughness={0.5} metalness={0.3} />
      </mesh>
      {/* Manhole rim (at grade) */}
      <mesh position={[0, 0.2, 0]}>
        <cylinderGeometry args={[2.5, 2.5, 0.4, 16]} />
        <meshStandardMaterial color="#4b5563" roughness={0.6} metalness={0.4} />
      </mesh>
      {/* Manhole cover */}
      <mesh position={[0, 0.5, 0]}>
        <cylinderGeometry args={[1.5, 1.5, 0.15, 16]} />
        <meshStandardMaterial color="#374151" roughness={0.8} metalness={0.6} />
      </mesh>
      {/* Label */}
      <Text position={[0, 3, 0]} fontSize={1.5} color="white" anchorX="center">
        {mh.label}
      </Text>
      {selected && (
        <Html position={[0, 5, 0]} center distanceFactor={10} style={{ pointerEvents: "none" }}>
          <div className="bg-slate-900/95 backdrop-blur-sm border border-blue-500/50 rounded-lg p-3 text-white text-xs whitespace-nowrap shadow-xl">
            <p className="font-bold text-blue-400">{mh.label}</p>
            <p className="text-slate-300 mt-1">Depth: {mh.depth.toFixed(1)} VF · Ø{mh.diameter}ft</p>
            <p className="text-blue-400 font-mono mt-1">{formatCurrency(mh.cost)}</p>
          </div>
        </Html>
      )}
    </group>
  );
}

// ─── Material Stack Component ─────────────────────────────────────────

function MaterialStack({ obj, selected, onClick }: { obj: SiteObject; selected: boolean; onClick: () => void }) {
  return (
    <group position={obj.position}>
      <mesh onClick={(e) => { e.stopPropagation(); onClick(); }}>
        <boxGeometry args={[obj.dimensions.length, obj.dimensions.height, obj.dimensions.width]} />
        <meshStandardMaterial color={selected ? "#60a5fa" : obj.color} roughness={0.5} />
      </mesh>
      <Text position={[0, obj.dimensions.height + 1, 0]} fontSize={1.2} color="white" anchorX="center" maxWidth={15}>
        {obj.label}
      </Text>
      {selected && (
        <Html position={[0, obj.dimensions.height + 4, 0]} center distanceFactor={10} style={{ pointerEvents: "none" }}>
          <div className="bg-slate-900/95 backdrop-blur-sm border border-blue-500/50 rounded-lg p-3 text-white text-xs whitespace-nowrap shadow-xl">
            <p className="font-bold text-blue-400">{obj.label}</p>
            <p className="text-slate-300 mt-1">{obj.quantity.toLocaleString()} {obj.unit}</p>
            <p className="text-blue-400 font-mono mt-1">{formatCurrency(obj.cost)}</p>
          </div>
        </Html>
      )}
    </group>
  );
}

// ─── Ground with grid ─────────────────────────────────────────────────

function Ground({ width, depth }: { width: number; depth: number }) {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[width / 2, -0.1, depth / 2]} receiveShadow>
      <planeGeometry args={[width + 40, depth + 40]} />
      <meshStandardMaterial color="#1a2332" roughness={0.95} />
    </mesh>
  );
}

// ─── Trench visualization ─────────────────────────────────────────────

function Trench({ pipe }: { pipe: PipeSegment }) {
  const dx = pipe.end[0] - pipe.start[0];
  const dz = pipe.end[2] - pipe.start[2];
  const length = Math.sqrt(dx * dx + dz * dz);
  const midX = (pipe.start[0] + pipe.end[0]) / 2;
  const midZ = (pipe.start[2] + pipe.end[2]) / 2;
  const angle = Math.atan2(dz, dx);

  return (
    <mesh position={[midX, -pipe.depth * 0.15, midZ]} rotation={[0, angle, 0]}>
      <boxGeometry args={[length, pipe.depth * 0.3, 3]} />
      <meshStandardMaterial color="#44301a" transparent opacity={0.3} roughness={0.9} />
    </mesh>
  );
}

// ─── Main Exported Component ──────────────────────────────────────────

export function Site3DViewer({ lineItems, projectName, projectType, rooms }: SiteSceneProps) {
  const [viewMode, setViewMode] = useState<"3d" | "2d">("3d");
  const [glError, setGlError] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const hasRooms = rooms && rooms.length > 0;
  
  // Smart detection: determine the best 3D visualization mode
  const projectMode = useMemo(() => detectProjectMode(lineItems), [lineItems]);
  const isCivil = projectMode === "pipe_network" || projectMode === "mixed";

  // Build layouts
  const network = useMemo(() => isCivil && !hasRooms ? buildPipeNetwork(lineItems) : null, [lineItems, isCivil, hasRooms]);
  const roomsLayout = useMemo(() => hasRooms ? buildRoomsLayout(lineItems, rooms!) : null, [lineItems, rooms, hasRooms]);
  const sitePlan = useMemo(() => !isCivil && !hasRooms ? buildSitePlan(lineItems) : null, [lineItems, isCivil, hasRooms]);

  const totalCost = lineItems.reduce((sum, i) => sum + i.totalCost, 0);

  const sceneWidth = network ? network.bounds.maxX - network.bounds.minX 
    : sitePlan ? sitePlan.bounds.maxX - sitePlan.bounds.minX
    : roomsLayout ? roomsLayout.width : 200;
  const sceneDepth = network ? network.bounds.maxZ - network.bounds.minZ 
    : sitePlan ? sitePlan.bounds.maxZ - sitePlan.bounds.minZ
    : roomsLayout ? roomsLayout.height : 200;

  const modeLabel = network ? `${network.pipes.length} pipes · ${network.manholes.length} manholes · ${network.objects.length} other`
    : sitePlan ? `${sitePlan.areas.length} site areas · ${sitePlan.areas.filter(a => a.type === "pond").length} ponds · ${sitePlan.areas.filter(a => a.type === "residential").length} residential zones`
    : roomsLayout ? `${roomsLayout.objects.length} areas detected`
    : `${lineItems.length} items`;

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
        <div>
          <h3 className="text-lg font-bold text-white">🏗️ Interactive Site Model</h3>
          <p className="text-xs text-slate-500">
            {modeLabel}
            {" · "}{formatCurrency(totalCost)}
          </p>
        </div>
        <div className="flex bg-slate-800 rounded-lg p-1">
          <button
            onClick={() => setViewMode("3d")}
            className={`px-3 py-1.5 text-xs rounded font-medium ${viewMode === "3d" ? "bg-blue-600 text-white" : "text-slate-400"}`}
          >
            3D View
          </button>
          <button
            onClick={() => setViewMode("2d")}
            className={`px-3 py-1.5 text-xs rounded font-medium ${viewMode === "2d" ? "bg-blue-600 text-white" : "text-slate-400"}`}
          >
            2D Map
          </button>
        </div>
      </div>

      <div className="h-[400px] sm:h-[500px] md:h-[600px] bg-slate-950 rounded-xl border border-slate-800 relative overflow-hidden touch-none">
        {viewMode === "3d" && !glError ? (
          <Canvas
            shadows
            camera={{
              position: [sceneWidth / 2, sceneWidth * 0.5, sceneDepth + 50],
              fov: 45,
              near: 0.1,
              far: 5000,
            }}
            gl={{ antialias: true, alpha: false, powerPreference: "default" }}
            onCreated={({ gl }) => {
              gl.setClearColor("#0a1628");
              gl.toneMapping = THREE.ACESFilmicToneMapping;
            }}
            onError={() => setGlError(true)}
          >
            <ambientLight intensity={0.5} />
            <directionalLight position={[sceneWidth, 100, sceneDepth / 2]} intensity={1} castShadow />
            <directionalLight position={[-50, 50, -50]} intensity={0.3} />

            <Ground width={sceneWidth} depth={sceneDepth} />
            <Grid
              args={[sceneWidth + 40, sceneDepth + 40]}
              position={[sceneWidth / 2, 0.01, sceneDepth / 2]}
              cellColor="#1e3a5f"
              sectionColor="#2563eb"
              sectionSize={50}
              cellSize={10}
              fadeDistance={500}
            />

            {network && (
              <>
                {/* Trenches */}
                {network.pipes.filter(p => p.type === "main").map(p => (
                  <Trench key={`trench-${p.id}`} pipe={p} />
                ))}
                {/* Pipes */}
                {network.pipes.map(pipe => (
                  <Pipe3D
                    key={pipe.id}
                    pipe={pipe}
                    selected={selectedId === pipe.id}
                    onClick={() => setSelectedId(selectedId === pipe.id ? null : pipe.id)}
                  />
                ))}
                {/* Manholes */}
                {network.manholes.map(mh => (
                  <Manhole3D
                    key={mh.id}
                    mh={mh}
                    selected={selectedId === mh.id}
                    onClick={() => setSelectedId(selectedId === mh.id ? null : mh.id)}
                  />
                ))}
                {/* Other objects */}
                {network.objects.map(obj => (
                  <MaterialStack
                    key={obj.id}
                    obj={obj}
                    selected={selectedId === obj.id}
                    onClick={() => setSelectedId(selectedId === obj.id ? null : obj.id)}
                  />
                ))}
              </>
            )}

            {roomsLayout && roomsLayout.objects.map((obj, i) => (
              <group key={i} position={[obj.x + obj.w / 2, 0.5, obj.z + obj.d / 2]}>
                <mesh onClick={(e) => { e.stopPropagation(); setSelectedId(obj.id); }}>
                  <boxGeometry args={[obj.w, 1, obj.d]} />
                  <meshStandardMaterial color={selectedId === obj.id ? "#2563eb" : obj.color} />
                </mesh>
                <Text position={[0, 2, 0]} fontSize={Math.max(1, obj.w / 8)} color="white" anchorX="center">
                  {obj.name}
                </Text>
              </group>
            ))}

            {/* Site Plan areas (for residential/conceptual projects like IHCW) */}
            {sitePlan && sitePlan.areas.map(area => (
              <SitePlanArea3D
                key={area.id}
                area={area}
                selected={selectedId === area.id}
                onClick={() => setSelectedId(selectedId === area.id ? null : area.id)}
              />
            ))}

            <OrbitControls
              makeDefault
              target={[sceneWidth / 2, 0, sceneDepth / 2]}
              minPolarAngle={0.1}
              maxPolarAngle={Math.PI / 2.05}
              minDistance={10}
              maxDistance={sceneWidth * 2}
              enableDamping
              dampingFactor={0.05}
              touches={{ ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN }}
            />
            <Environment preset="city" />
          </Canvas>
        ) : viewMode === "2d" || glError ? (
          <div className="w-full h-full overflow-auto p-4 flex items-center justify-center">
            {network ? (
              <svg
                width="100%"
                height="100%"
                viewBox={`${network.bounds.minX - 10} ${network.bounds.minZ - 10} ${sceneWidth + 20} ${sceneDepth + 20}`}
                className="max-w-full max-h-full"
              >
                {/* Pipes */}
                {network.pipes.map(pipe => (
                  <line
                    key={pipe.id}
                    x1={pipe.start[0]}
                    y1={pipe.start[2]}
                    x2={pipe.end[0]}
                    y2={pipe.end[2]}
                    stroke={pipe.color}
                    strokeWidth={pipe.diameter / 4}
                    opacity={0.8}
                    onClick={() => setSelectedId(pipe.id)}
                    className="cursor-pointer"
                  />
                ))}
                {/* Manholes */}
                {network.manholes.map(mh => (
                  <g key={mh.id} onClick={() => setSelectedId(mh.id)} className="cursor-pointer">
                    <circle cx={mh.position[0]} cy={mh.position[2]} r={3} fill="#6b7280" stroke="#93c5fd" strokeWidth={0.5} />
                    <text x={mh.position[0]} y={mh.position[2] - 5} textAnchor="middle" fill="white" fontSize={3}>{mh.label}</text>
                  </g>
                ))}
                {/* Other objects */}
                {network.objects.map(obj => (
                  <rect
                    key={obj.id}
                    x={obj.position[0] - 5}
                    y={obj.position[2] - 4}
                    width={10}
                    height={8}
                    fill={obj.color}
                    opacity={0.6}
                    rx={1}
                    onClick={() => setSelectedId(obj.id)}
                    className="cursor-pointer"
                  />
                ))}
              </svg>
            ) : (
              <p className="text-slate-400">2D map view</p>
            )}
            {/* Site Plan 2D fallback */}
            {!network && sitePlan && (
              <svg
                width="100%"
                height="100%"
                viewBox={`${sitePlan.bounds.minX - 10} ${sitePlan.bounds.minZ - 10} ${sceneWidth + 20} ${sceneDepth + 20}`}
                className="max-w-full max-h-full"
              >
                {sitePlan.areas.map(area => (
                  <g key={area.id} onClick={() => setSelectedId(area.id)} className="cursor-pointer">
                    {area.type === "pond" ? (
                      <ellipse
                        cx={area.position[0]}
                        cy={area.position[2]}
                        rx={area.dimensions.length / 2}
                        ry={area.dimensions.width / 2}
                        fill={area.color}
                        opacity={0.5}
                        stroke={selectedId === area.id ? "#60a5fa" : "#1e3a5f"}
                        strokeWidth={selectedId === area.id ? 2 : 0.5}
                      />
                    ) : (
                      <rect
                        x={area.position[0] - area.dimensions.length / 2}
                        y={area.position[2] - area.dimensions.width / 2}
                        width={area.dimensions.length}
                        height={area.dimensions.width}
                        fill={area.color}
                        opacity={0.5}
                        rx={2}
                        stroke={selectedId === area.id ? "#60a5fa" : "#1e3a5f"}
                        strokeWidth={selectedId === area.id ? 2 : 0.5}
                      />
                    )}
                    <text
                      x={area.position[0]}
                      y={area.position[2]}
                      textAnchor="middle"
                      dominantBaseline="central"
                      fill="white"
                      fontSize={Math.max(3, area.dimensions.length / 8)}
                    >
                      {area.name.length > 20 ? area.name.slice(0, 18) + "…" : area.name}
                    </text>
                  </g>
                ))}
              </svg>
            )}
          </div>
        ) : null}

        <div className="absolute bottom-3 left-3 text-xs text-slate-500 bg-slate-900/80 rounded px-2 py-1">
          🖱️ Orbit · Scroll zoom · Pinch on mobile · Click for details
        </div>
      </div>

      {/* Mobile tip */}
      <div className="sm:hidden p-3 bg-slate-900/50 rounded-lg border border-slate-800 text-xs text-slate-500">
        💡 Use two fingers to rotate and zoom. Tap items for cost details. Switch to 2D if 3D is slow.
      </div>
    </div>
  );
}
