"use client";

import React, { useState } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Grid, Text, Html, Environment, ContactShadows } from "@react-three/drei";
import * as THREE from "three";

interface SceneObject {
  id: string;
  label: string;
  geometry: {
    shape: string;
    position: number[];
    dimensions: Record<string, number>;
    rotation: number[];
  };
  material: {
    color: string;
    opacity: number;
    metalness: number;
    wireframe: boolean;
  };
  data: Record<string, unknown>;
}

interface VolumeSceneProps {
  objects: SceneObject[];
  scene?: { width_ft: number; depth_ft: number; grid_spacing_ft: number };
}

function SceneObject3D({ obj, selected, onClick }: {
  obj: SceneObject;
  selected: boolean;
  onClick: () => void;
}) {
  const [hovered, setHovered] = useState(false);
  const dims = obj.geometry.dimensions;
  const pos = obj.geometry.position as [number, number, number];
  const rot = obj.geometry.rotation as [number, number, number];

  const color = new THREE.Color(obj.material.color);
  if (selected) color.multiplyScalar(1.4);
  if (hovered) color.multiplyScalar(1.2);

  return (
    <group position={pos} rotation={rot}>
      <mesh
        onClick={(e) => { e.stopPropagation(); onClick(); }}
        onPointerOver={(e) => { e.stopPropagation(); setHovered(true); document.body.style.cursor = "pointer"; }}
        onPointerOut={() => { setHovered(false); document.body.style.cursor = "default"; }}
        castShadow
        receiveShadow
      >
        {obj.geometry.shape === "cylinder" ? (
          <cylinderGeometry args={[dims.radius || 0.5, dims.radius || 0.5, dims.length || dims.height || 1, 16]} />
        ) : (
          <boxGeometry args={[dims.length || 1, dims.height || 1, dims.width || 1]} />
        )}
        <meshStandardMaterial
          color={color}
          transparent
          opacity={obj.material.opacity}
          roughness={0.4}
          metalness={obj.material.metalness}
          wireframe={obj.material.wireframe}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* Label */}
      <Text
        position={[0, (dims.height || 1) / 2 + 1.5, 0]}
        fontSize={1}
        color="white"
        anchorX="center"
        outlineWidth={0.05}
        outlineColor="#000000"
      >
        {obj.label}
      </Text>

      {/* Selection popup */}
      {selected && (
        <Html position={[0, (dims.height || 1) / 2 + 3, 0]} center distanceFactor={10} style={{ pointerEvents: "none" }}>
          <div className="bg-slate-900/95 backdrop-blur-sm border border-blue-500/50 rounded-lg p-3 text-white text-xs whitespace-nowrap shadow-xl">
            <p className="font-bold text-blue-400 mb-1">{obj.label}</p>
            <div className="space-y-0.5 text-slate-300">
              {dims.length && <p>Length: {dims.length.toFixed(1)} ft</p>}
              {dims.width && <p>Width: {dims.width.toFixed(1)} ft</p>}
              {dims.height && <p>Height: {dims.height.toFixed(1)} ft</p>}
              {dims.radius && <p>Radius: {dims.radius.toFixed(2)} ft</p>}
            </div>
          </div>
        </Html>
      )}

      {/* Dimension lines */}
      {selected && dims.length && dims.length > 2 && (
        <>
          {/* Length arrow */}
          <mesh position={[0, (dims.height || 1) / 2 + 0.5, (dims.width || 1) / 2 + 1]}>
            <boxGeometry args={[dims.length, 0.05, 0.05]} />
            <meshBasicMaterial color="#60a5fa" />
          </mesh>
          <Text
            position={[0, (dims.height || 1) / 2 + 0.8, (dims.width || 1) / 2 + 1]}
            fontSize={0.6}
            color="#60a5fa"
            anchorX="center"
          >
            {dims.length.toFixed(1)}&apos;
          </Text>
        </>
      )}
    </group>
  );
}

export function VolumeScene({ objects, scene }: VolumeSceneProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const width = scene?.width_ft || 100;
  const depth = scene?.depth_ft || 50;
  const gridSpacing = scene?.grid_spacing_ft || 10;

  return (
    <Canvas
      shadows
      camera={{
        position: [width / 2, width * 0.4, depth + width * 0.3],
        fov: 45,
        near: 0.1,
        far: 5000,
      }}
      gl={{ antialias: true, alpha: false, powerPreference: "default" }}
      onCreated={({ gl }) => {
        gl.setClearColor("#0a1628");
        gl.toneMapping = THREE.ACESFilmicToneMapping;
      }}
    >
      <ambientLight intensity={0.5} />
      <directionalLight position={[width, 50, depth / 2]} intensity={1} castShadow />
      <directionalLight position={[-20, 30, -20]} intensity={0.3} />

      {/* Ground */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[width / 2, -0.1, depth / 2]} receiveShadow>
        <planeGeometry args={[width + 40, depth + 40]} />
        <meshStandardMaterial color="#1a2332" roughness={0.95} />
      </mesh>

      <Grid
        args={[width + 20, depth + 20]}
        position={[width / 2, 0.01, depth / 2]}
        cellColor="#1e3a5f"
        sectionColor="#2563eb"
        sectionSize={gridSpacing}
        cellSize={gridSpacing / 5}
        fadeDistance={300}
      />

      <ContactShadows position={[width / 2, -0.09, depth / 2]} opacity={0.3} scale={width} blur={2} />

      {objects.map((obj) => (
        <SceneObject3D
          key={obj.id}
          obj={obj}
          selected={selectedId === obj.id}
          onClick={() => setSelectedId(selectedId === obj.id ? null : obj.id)}
        />
      ))}

      <OrbitControls
        makeDefault
        target={[width / 2, 0, depth / 2]}
        minPolarAngle={0.1}
        maxPolarAngle={Math.PI / 2.05}
        minDistance={5}
        maxDistance={width * 3}
        enableDamping
        dampingFactor={0.05}
        touches={{ ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN }}
      />
      <Environment preset="city" />
    </Canvas>
  );
}
