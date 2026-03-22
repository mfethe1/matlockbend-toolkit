"use client";

import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { OrbitControls, Text, Line, Html } from "@react-three/drei";
import { useRef, useState, useMemo, Suspense } from "react";
import * as THREE from "three";

/* ── Types ─────────────────────────────────────────────────────── */
interface Room {
  id: string;
  name: string;
  area: number;      // sqft
  perimeter: number;  // lf
  doors: number;
  windows: number;
}

interface FloorPlan3DProps {
  rooms: Room[];
  onRoomClick?: (room: Room) => void;
}

/* ── Color palette for room types ─────────────────────────────── */
const ROOM_COLORS: Record<string, string> = {
  bedroom: "#8B9FCA",
  bathroom: "#7FC4C4",
  kitchen: "#E8A87C",
  living: "#B5D99C",
  dining: "#D4A5D9",
  garage: "#A0A0A0",
  laundry: "#C4B5D4",
  office: "#D4C495",
  closet: "#C4C4C4",
  hallway: "#D4D4B5",
  entry: "#C4D4A5",
  default: "#B5C4D4",
};

function getRoomType(name: string): string {
  const lower = name.toLowerCase();
  if (lower.includes("bed") || lower.includes("master bed")) return "bedroom";
  if (lower.includes("bath")) return "bathroom";
  if (lower.includes("kitchen")) return "kitchen";
  if (lower.includes("living") || lower.includes("family") || lower.includes("great")) return "living";
  if (lower.includes("dining")) return "dining";
  if (lower.includes("garage")) return "garage";
  if (lower.includes("laundry")) return "laundry";
  if (lower.includes("office") || lower.includes("study")) return "office";
  if (lower.includes("closet")) return "closet";
  if (lower.includes("hall")) return "hallway";
  if (lower.includes("entry") || lower.includes("foyer")) return "entry";
  return "default";
}

function getRoomColor(name: string): string {
  return ROOM_COLORS[getRoomType(name)] || ROOM_COLORS.default;
}

/* ── Layout engine: pack rooms into a rough floor plan ────────── */
interface RoomLayout {
  room: Room;
  x: number;
  z: number;
  width: number;
  depth: number;
  height: number;
  color: string;
}

function layoutRooms(rooms: Room[]): RoomLayout[] {
  // Calculate dimensions from area. Use perimeter to hint at aspect ratio.
  // For a rectangle: P = 2(w+d), A = w*d
  // w + d = P/2, w*d = A → quadratic
  const layouts: RoomLayout[] = [];
  
  // Sort: larger rooms first for better packing
  const sorted = [...rooms].sort((a, b) => b.area - a.area);
  
  // Simple grid layout with intelligent placement
  let currentX = 0;
  let currentZ = 0;
  let rowMaxDepth = 0;
  const maxRowWidth = 60; // ft
  const wallThickness = 0.5;
  const ceilingHeight = 9;

  for (const room of sorted) {
    // Calculate width/depth from area and perimeter
    const halfPerim = room.perimeter / 2;
    const discriminant = halfPerim * halfPerim - 4 * room.area;
    let width: number;
    let depth: number;

    if (discriminant > 0) {
      width = (halfPerim + Math.sqrt(discriminant)) / 2;
      depth = room.area / width;
    } else {
      // Square-ish room
      width = Math.sqrt(room.area);
      depth = width;
    }

    // Clamp aspect ratio to reasonable bounds
    if (width / depth > 3) {
      width = Math.sqrt(room.area * 2);
      depth = room.area / width;
    }
    if (depth / width > 3) {
      depth = Math.sqrt(room.area * 2);
      width = room.area / depth;
    }

    // Check if room fits in current row
    if (currentX + width > maxRowWidth && currentX > 0) {
      currentX = 0;
      currentZ += rowMaxDepth + wallThickness;
      rowMaxDepth = 0;
    }

    // Determine height (garage is taller, bathrooms shorter ceiling feeling)
    let height = ceilingHeight;
    const roomType = getRoomType(room.name);
    if (roomType === "garage") height = 10;

    layouts.push({
      room,
      x: currentX + width / 2,
      z: currentZ + depth / 2,
      width,
      depth,
      height,
      color: getRoomColor(room.name),
    });

    currentX += width + wallThickness;
    rowMaxDepth = Math.max(rowMaxDepth, depth);
  }

  // Center the layout
  const minX = Math.min(...layouts.map(l => l.x - l.width / 2));
  const maxX = Math.max(...layouts.map(l => l.x + l.width / 2));
  const minZ = Math.min(...layouts.map(l => l.z - l.depth / 2));
  const maxZ = Math.max(...layouts.map(l => l.z + l.depth / 2));
  const centerX = (minX + maxX) / 2;
  const centerZ = (minZ + maxZ) / 2;

  for (const layout of layouts) {
    layout.x -= centerX;
    layout.z -= centerZ;
  }

  return layouts;
}

/* ── Individual Room Mesh ─────────────────────────────────────── */
function RoomMesh({
  layout,
  isHovered,
  isSelected,
  onHover,
  onClick,
  showLabels,
  viewMode,
}: {
  layout: RoomLayout;
  isHovered: boolean;
  isSelected: boolean;
  onHover: (hovering: boolean) => void;
  onClick: () => void;
  showLabels: boolean;
  viewMode: "3d" | "top";
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  const edgesRef = useRef<THREE.LineSegments>(null);
  
  const wallHeight = viewMode === "top" ? 0.3 : layout.height;
  const scale = isHovered ? 1.02 : 1.0;
  const opacity = isSelected ? 0.95 : isHovered ? 0.85 : 0.7;

  // Animate on hover
  useFrame(() => {
    if (meshRef.current) {
      meshRef.current.scale.x = THREE.MathUtils.lerp(meshRef.current.scale.x, scale, 0.1);
      meshRef.current.scale.z = THREE.MathUtils.lerp(meshRef.current.scale.z, scale, 0.1);
    }
  });

  const geometry = useMemo(
    () => new THREE.BoxGeometry(layout.width, wallHeight, layout.depth),
    [layout.width, wallHeight, layout.depth]
  );

  const edgeGeometry = useMemo(
    () => new THREE.EdgesGeometry(geometry),
    [geometry]
  );

  const color = useMemo(() => new THREE.Color(layout.color), [layout.color]);
  const highlightColor = useMemo(() => {
    const c = new THREE.Color(layout.color);
    c.multiplyScalar(1.3);
    return c;
  }, [layout.color]);

  return (
    <group position={[layout.x, wallHeight / 2, layout.z]}>
      {/* Room volume */}
      <mesh
        ref={meshRef}
        geometry={geometry}
        onPointerOver={(e) => { e.stopPropagation(); onHover(true); }}
        onPointerOut={() => onHover(false)}
        onClick={(e) => { e.stopPropagation(); onClick(); }}
      >
        <meshStandardMaterial
          color={isHovered || isSelected ? highlightColor : color}
          transparent
          opacity={opacity}
          roughness={0.4}
          metalness={0.1}
        />
      </mesh>

      {/* Edges */}
      <lineSegments ref={edgesRef} geometry={edgeGeometry}>
        <lineBasicMaterial
          color={isSelected ? "#1e40af" : "#374151"}
          linewidth={isSelected ? 2 : 1}
        />
      </lineSegments>

      {/* Room label */}
      {showLabels && (
        <Text
          position={[0, wallHeight / 2 + 0.5, 0]}
          fontSize={Math.min(layout.width, layout.depth) * 0.15}
          color="#1f2937"
          anchorX="center"
          anchorY="middle"
          maxWidth={layout.width * 0.9}
        >
          {layout.room.name}
        </Text>
      )}

      {/* Area label */}
      {showLabels && (
        <Text
          position={[0, wallHeight / 2 + 0.2, 0]}
          fontSize={Math.min(layout.width, layout.depth) * 0.1}
          color="#6b7280"
          anchorX="center"
          anchorY="top"
          maxWidth={layout.width * 0.9}
        >
          {layout.room.area.toLocaleString()} sf
        </Text>
      )}

      {/* Door indicators — placed along walls */}
      {viewMode === "3d" && Array.from({ length: layout.room.doors }).map((_, i) => {
        // Distribute doors along the 4 walls
        const wallIndex = i % 4;
        const doorWidth = 3;
        const doorHeight = 6.5;
        const wallOffset = ((Math.floor(i / 4) + 1) / (Math.floor(layout.room.doors / 4) + 2));
        
        let dx = 0, dz = 0, gw = doorWidth, gd = 0.4;
        switch (wallIndex) {
          case 0: // front wall (+z)
            dx = (wallOffset - 0.5) * layout.width * 0.6;
            dz = layout.depth / 2;
            break;
          case 1: // back wall (-z)
            dx = (wallOffset - 0.5) * layout.width * 0.6;
            dz = -layout.depth / 2;
            break;
          case 2: // right wall (+x)
            dx = layout.width / 2;
            dz = (wallOffset - 0.5) * layout.depth * 0.6;
            gw = 0.4;
            gd = doorWidth;
            break;
          case 3: // left wall (-x)
            dx = -layout.width / 2;
            dz = (wallOffset - 0.5) * layout.depth * 0.6;
            gw = 0.4;
            gd = doorWidth;
            break;
        }
        
        return (
          <mesh key={`door-${i}`} position={[dx, doorHeight / 2, dz]}>
            <boxGeometry args={[gw, doorHeight, gd]} />
            <meshStandardMaterial color="#8B4513" opacity={0.9} transparent />
          </mesh>
        );
      })}

      {/* Window indicators — placed along walls */}
      {viewMode === "3d" && Array.from({ length: layout.room.windows }).map((_, i) => {
        const wallIndex = i % 4;
        const windowWidth = 3;
        const windowHeight = 3;
        const sillHeight = wallHeight * 0.45; // window center height
        const wallPos = ((Math.floor(i / 4) + 1) / (Math.floor(layout.room.windows / 4) + 2));
        
        let wx = 0, wz = 0, gw = windowWidth, gd = 0.2;
        switch (wallIndex) {
          case 0: // front
            wx = (wallPos - 0.5) * layout.width * 0.7;
            wz = layout.depth / 2;
            break;
          case 1: // back
            wx = (wallPos - 0.5) * layout.width * 0.7;
            wz = -layout.depth / 2;
            break;
          case 2: // right
            wx = layout.width / 2;
            wz = (wallPos - 0.5) * layout.depth * 0.7;
            gw = 0.2;
            gd = windowWidth;
            break;
          case 3: // left
            wx = -layout.width / 2;
            wz = (wallPos - 0.5) * layout.depth * 0.7;
            gw = 0.2;
            gd = windowWidth;
            break;
        }
        
        return (
          <mesh key={`window-${i}`} position={[wx, sillHeight, wz]}>
            <boxGeometry args={[gw, windowHeight, gd]} />
            <meshStandardMaterial color="#87CEEB" opacity={0.5} transparent />
          </mesh>
        );
      })}

      {/* Selection indicator tooltip */}
      {isSelected && (
        <Html position={[0, wallHeight + 2, 0]} center>
          <div className="bg-white rounded-lg shadow-lg border border-slate-200 p-3 min-w-[180px] text-sm pointer-events-none">
            <p className="font-bold text-slate-900">{layout.room.name}</p>
            <div className="mt-1 space-y-0.5 text-slate-600">
              <p>📐 {layout.room.area.toLocaleString()} sq ft</p>
              <p>📏 {layout.room.perimeter.toLocaleString()} LF perimeter</p>
              <p>🚪 {layout.room.doors} door{layout.room.doors !== 1 ? "s" : ""}</p>
              <p>🪟 {layout.room.windows} window{layout.room.windows !== 1 ? "s" : ""}</p>
              <p className="text-xs text-slate-400 mt-1">
                {Math.round(layout.width)}' × {Math.round(layout.depth)}'
              </p>
            </div>
          </div>
        </Html>
      )}
    </group>
  );
}

/* ── Floor/Ground Plane ───────────────────────────────────────── */
function FloorPlane({ size }: { size: number }) {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]} receiveShadow>
      <planeGeometry args={[size, size]} />
      <meshStandardMaterial color="#f1f5f9" roughness={0.8} />
    </mesh>
  );
}

/* ── Grid helper ──────────────────────────────────────────────── */
function FloorGrid({ size }: { size: number }) {
  return (
    <gridHelper
      args={[size, size, "#e2e8f0", "#e2e8f0"]}
      position={[0, 0.01, 0]}
    />
  );
}

/* ── Dimension lines between rooms ────────────────────────────── */
function DimensionAnnotations({ layouts }: { layouts: RoomLayout[] }) {
  if (layouts.length === 0) return null;

  const minX = Math.min(...layouts.map(l => l.x - l.width / 2));
  const maxX = Math.max(...layouts.map(l => l.x + l.width / 2));
  const minZ = Math.min(...layouts.map(l => l.z - l.depth / 2));
  const maxZ = Math.max(...layouts.map(l => l.z + l.depth / 2));

  const totalWidth = Math.round(maxX - minX);
  const totalDepth = Math.round(maxZ - minZ);

  return (
    <group>
      {/* Overall width */}
      <Line
        points={[[minX, 0.1, maxZ + 3], [maxX, 0.1, maxZ + 3]]}
        color="#6366f1"
        lineWidth={2}
      />
      <Text
        position={[(minX + maxX) / 2, 0.1, maxZ + 4]}
        fontSize={1}
        color="#6366f1"
        anchorX="center"
        rotation={[-Math.PI / 2, 0, 0]}
      >
        {totalWidth}&apos;
      </Text>

      {/* Overall depth */}
      <Line
        points={[[maxX + 3, 0.1, minZ], [maxX + 3, 0.1, maxZ]]}
        color="#6366f1"
        lineWidth={2}
      />
      <Text
        position={[maxX + 4, 0.1, (minZ + maxZ) / 2]}
        fontSize={1}
        color="#6366f1"
        anchorX="center"
        rotation={[-Math.PI / 2, 0, Math.PI / 2]}
      >
        {totalDepth}&apos;
      </Text>
    </group>
  );
}

/* ── Camera Controller ────────────────────────────────────────── */
function CameraSetup({ viewMode }: { viewMode: "3d" | "top" }) {
  const { camera } = useThree();
  
  useFrame(() => {
    if (viewMode === "top") {
      camera.position.y = THREE.MathUtils.lerp(camera.position.y, 80, 0.05);
      camera.position.x = THREE.MathUtils.lerp(camera.position.x, 0, 0.05);
      camera.position.z = THREE.MathUtils.lerp(camera.position.z, 0.1, 0.05);
    }
  });

  return null;
}

/* ── Main Scene ───────────────────────────────────────────────── */
function Scene({
  rooms,
  onRoomClick,
  showLabels,
  showDimensions,
  viewMode,
}: {
  rooms: Room[];
  onRoomClick?: (room: Room) => void;
  showLabels: boolean;
  showDimensions: boolean;
  viewMode: "3d" | "top";
}) {
  const [hoveredRoom, setHoveredRoom] = useState<string | null>(null);
  const [selectedRoom, setSelectedRoom] = useState<string | null>(null);

  const layouts = useMemo(() => layoutRooms(rooms), [rooms]);
  
  const totalArea = rooms.reduce((sum, r) => sum + r.area, 0);
  const gridSize = Math.max(Math.ceil(Math.sqrt(totalArea) * 2), 80);

  return (
    <>
      <CameraSetup viewMode={viewMode} />
      
      {/* Lighting */}
      <ambientLight intensity={0.6} />
      <directionalLight
        position={[30, 40, 20]}
        intensity={0.8}
        castShadow
        shadow-mapSize={[2048, 2048]}
      />
      <directionalLight position={[-20, 30, -10]} intensity={0.3} />
      <hemisphereLight args={["#87CEEB", "#f0f0f0", 0.4]} />

      {/* Ground */}
      <FloorPlane size={gridSize} />
      <FloorGrid size={gridSize} />

      {/* Rooms */}
      {layouts.map((layout) => (
        <RoomMesh
          key={layout.room.id}
          layout={layout}
          isHovered={hoveredRoom === layout.room.id}
          isSelected={selectedRoom === layout.room.id}
          onHover={(hovering) => setHoveredRoom(hovering ? layout.room.id : null)}
          onClick={() => {
            setSelectedRoom(
              selectedRoom === layout.room.id ? null : layout.room.id
            );
            onRoomClick?.(layout.room);
          }}
          showLabels={showLabels}
          viewMode={viewMode}
        />
      ))}

      {/* Dimension annotations */}
      {showDimensions && <DimensionAnnotations layouts={layouts} />}

      {/* Controls */}
      <OrbitControls
        enableDamping
        dampingFactor={0.05}
        minDistance={10}
        maxDistance={150}
        maxPolarAngle={viewMode === "top" ? 0.1 : Math.PI / 2 - 0.05}
        target={[0, 0, 0]}
      />
    </>
  );
}

/* ── Loading Fallback ─────────────────────────────────────────── */
function LoadingFallback() {
  return (
    <div className="absolute inset-0 flex items-center justify-center bg-slate-50">
      <div className="text-center">
        <div className="inline-block h-10 w-10 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent" />
        <p className="mt-3 text-sm text-slate-500">Loading 3D view...</p>
      </div>
    </div>
  );
}

/* ── Legend ────────────────────────────────────────────────────── */
function Legend({ rooms }: { rooms: Room[] }) {
  const types = new Set(rooms.map(r => getRoomType(r.name)));
  const typeLabels: Record<string, string> = {
    bedroom: "Bedrooms",
    bathroom: "Bathrooms",
    kitchen: "Kitchen",
    living: "Living Areas",
    dining: "Dining",
    garage: "Garage",
    laundry: "Laundry",
    office: "Office",
    closet: "Closets",
    hallway: "Hallways",
    entry: "Entry",
    default: "Other",
  };

  return (
    <div className="flex flex-wrap gap-2">
      {Array.from(types).map(type => (
        <span
          key={type}
          className="inline-flex items-center gap-1.5 text-xs text-slate-600 bg-white/80 backdrop-blur px-2 py-1 rounded-full border border-slate-200"
        >
          <span
            className="w-2.5 h-2.5 rounded-full"
            style={{ backgroundColor: ROOM_COLORS[type] || ROOM_COLORS.default }}
          />
          {typeLabels[type] || type}
        </span>
      ))}
    </div>
  );
}

/* ── Exported Component ───────────────────────────────────────── */
export default function FloorPlan3D({ rooms, onRoomClick }: FloorPlan3DProps) {
  const [viewMode, setViewMode] = useState<"3d" | "top">("3d");
  const [showLabels, setShowLabels] = useState(true);
  const [showDimensions, setShowDimensions] = useState(true);

  const totalArea = rooms.reduce((sum, r) => sum + r.area, 0);

  if (rooms.length === 0) {
    return (
      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-8 text-center">
        <p className="text-slate-500">No rooms to visualize</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-slate-200">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            🏠 3D Floor Plan
          </h3>
          <p className="text-sm text-slate-500">
            {rooms.length} rooms · {totalArea.toLocaleString()} sq ft total
          </p>
        </div>

        {/* View controls */}
        <div className="flex items-center gap-2">
          <div className="flex bg-slate-100 rounded-lg p-0.5">
            <button
              onClick={() => setViewMode("3d")}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
                viewMode === "3d"
                  ? "bg-white text-slate-900 shadow-sm"
                  : "text-slate-500 hover:text-slate-700"
              }`}
            >
              🧊 3D
            </button>
            <button
              onClick={() => setViewMode("top")}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
                viewMode === "top"
                  ? "bg-white text-slate-900 shadow-sm"
                  : "text-slate-500 hover:text-slate-700"
              }`}
            >
              📋 Top
            </button>
          </div>

          <button
            onClick={() => setShowLabels(!showLabels)}
            className={`px-3 py-1.5 text-xs font-medium rounded-lg transition border ${
              showLabels
                ? "bg-blue-50 text-blue-700 border-blue-200"
                : "bg-slate-50 text-slate-500 border-slate-200"
            }`}
          >
            Labels
          </button>

          <button
            onClick={() => setShowDimensions(!showDimensions)}
            className={`px-3 py-1.5 text-xs font-medium rounded-lg transition border ${
              showDimensions
                ? "bg-blue-50 text-blue-700 border-blue-200"
                : "bg-slate-50 text-slate-500 border-slate-200"
            }`}
          >
            Dims
          </button>
        </div>
      </div>

      {/* 3D Canvas */}
      <div className="relative h-[500px] bg-gradient-to-b from-sky-50 to-slate-100">
        <Suspense fallback={<LoadingFallback />}>
          <Canvas
            shadows
            camera={{
              position: [40, 35, 40],
              fov: 50,
              near: 0.1,
              far: 1000,
            }}
            gl={{ antialias: true }}
          >
            <Scene
              rooms={rooms}
              onRoomClick={onRoomClick}
              showLabels={showLabels}
              showDimensions={showDimensions}
              viewMode={viewMode}
            />
          </Canvas>
        </Suspense>

        {/* Legend overlay */}
        <div className="absolute bottom-3 left-3">
          <Legend rooms={rooms} />
        </div>

        {/* Controls hint */}
        <div className="absolute bottom-3 right-3 text-xs text-slate-400 bg-white/60 backdrop-blur px-2 py-1 rounded">
          🖱️ Drag to rotate · Scroll to zoom · Click room for details
        </div>
      </div>
    </div>
  );
}
