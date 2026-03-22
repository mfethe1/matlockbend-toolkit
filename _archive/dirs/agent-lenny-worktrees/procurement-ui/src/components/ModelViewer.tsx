"use client";

import { Canvas } from "@react-three/fiber";
import { OrbitControls, Text, Grid, Center } from "@react-three/drei";
import { useMemo } from "react";
import * as THREE from "three";

interface ModelViewerProps {
  rooms: {
    name: string;
    area: number;
    dimensions?: string; // e.g., "10x12" or "Layer: A-WALL"
  }[];
}

function Wall({ start, end, height = 9, thickness = 0.5 }: { start: [number, number], end: [number, number], height?: number, thickness?: number }) {
    const length = Math.sqrt(Math.pow(end[0] - start[0], 2) + Math.pow(end[1] - start[1], 2));
    const angle = Math.atan2(end[1] - start[1], end[0] - start[0]);
    const midX = (start[0] + end[0]) / 2;
    const midZ = (start[1] + end[1]) / 2;

    return (
        <mesh position={[midX, height / 2, midZ]} rotation={[0, -angle, 0]}>
            <boxGeometry args={[length, height, thickness]} />
            <meshStandardMaterial color="#cbd5e1" />
            <lineSegments>
                <edgesGeometry args={[new THREE.BoxGeometry(length, height, thickness)]} />
                <lineBasicMaterial color="#64748b" />
            </lineSegments>
        </mesh>
    );
}

function RoomLabel({ position, text }: { position: [number, number, number], text: string }) {
    return (
        <Text
            position={position}
            fontSize={0.5}
            color="#1e293b"
            anchorX="center"
            anchorY="middle"
            rotation={[-Math.PI / 2, 0, 0]}
        >
            {text}
        </Text>
    );
}

export default function ModelViewer({ rooms }: ModelViewerProps) {
  // Mock logic to convert room list to 3D positions if no real CAD coordinates exist yet
  // In a real flow, `dwg_parser.py` would provide exact [x,y] coordinates for lines.
  const visualElements = useMemo(() => {
    // If it's a CAD extraction with "Layer: ..." names, we might not have dims yet
    // So we generate a placeholder grid of rooms for visualization
    let offsetX = 0;
    const elements: React.JSX.Element[] = [];

    rooms.forEach((room, idx) => {
        // Approximate a square room from area
        const side = Math.sqrt(room.area || 100); 
        const x = offsetX;
        const z = 0;
        
        // 4 Walls
        elements.push(<Wall key={`w1-${idx}`} start={[x, z]} end={[x + side, z]} />);
        elements.push(<Wall key={`w2-${idx}`} start={[x + side, z]} end={[x + side, z + side]} />);
        elements.push(<Wall key={`w3-${idx}`} start={[x + side, z + side]} end={[x, z + side]} />);
        elements.push(<Wall key={`w4-${idx}`} start={[x, z + side]} end={[x, z]} />);

        // Floor
        elements.push(
            <mesh key={`f-${idx}`} position={[x + side / 2, 0.1, z + side / 2]} rotation={[-Math.PI / 2, 0, 0]}>
                <planeGeometry args={[side, side]} />
                <meshStandardMaterial color="#f1f5f9" />
            </mesh>
        );

        // Label
        elements.push(
            <RoomLabel key={`l-${idx}`} position={[x + side/2, 4, z + side/2]} text={`${room.name}\n${Math.round(room.area)} sq ft`} />
        );

        offsetX += side + 2; // Spacing
    });

    return elements;
  }, [rooms]);

  return (
    <div className="w-full h-[500px] bg-slate-50 rounded-xl overflow-hidden border border-slate-200 shadow-inner">
      <Canvas camera={{ position: [10, 15, 10], fov: 50 }}>
        <ambientLight intensity={0.7} />
        <directionalLight position={[10, 10, 5]} intensity={1} castShadow />
        <Center>
            {visualElements}
        </Center>
        <Grid infiniteGrid sectionColor="#94a3b8" cellColor="#e2e8f0" fadeDistance={30} />
        <OrbitControls makeDefault minPolarAngle={0} maxPolarAngle={Math.PI / 2.2} />
      </Canvas>
       <div className="absolute bottom-4 right-4 bg-white/90 backdrop-blur px-3 py-1 rounded-md text-xs text-slate-500 font-mono border border-slate-200">
          Auto-Extruded 3D Preview
       </div>
    </div>
  );
}
