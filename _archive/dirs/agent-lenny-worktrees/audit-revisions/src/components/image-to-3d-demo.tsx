"use client";

import React, { useState, useRef, useCallback, Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Environment, ContactShadows, Html, useGLTF, Center, Grid } from "@react-three/drei";
import * as THREE from "three";

// ─── GLB Model Viewer ──────────────────────────────────────────────────

function GLBModel({ url, onBoundsCalculated }: { url: string; onBoundsCalculated?: (box: THREE.Box3) => void }) {
  const { scene } = useGLTF(url);

  React.useEffect(() => {
    if (scene && onBoundsCalculated) {
      const box = new THREE.Box3().setFromObject(scene);
      onBoundsCalculated(box);
    }
  }, [scene, onBoundsCalculated]);

  return (
    <Center>
      <primitive object={scene} />
    </Center>
  );
}

function ModelFallback() {
  return (
    <Html center>
      <div className="flex items-center gap-2 text-slate-400 animate-pulse">
        <div className="w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        Loading 3D model...
      </div>
    </Html>
  );
}

// ─── Volume / Material Calculations ────────────────────────────────────

interface MaterialEstimate {
  concrete: { volume_cf: number; volume_cy: number; estimated_cost: number; weight_tons: number };
  rebar: { weight_lbs: number; estimated_cost: number };
  formwork: { area_sf: number; estimated_cost: number };
  total_estimated_cost: number;
}

interface Dimensions {
  width: number;
  height: number;
  depth: number;
}

function formatCurrency(n: number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
}

function VolumeCard({ label, value, unit, icon }: { label: string; value: number; unit: string; icon: string }) {
  return (
    <div className="bg-slate-800/60 border border-slate-700 rounded-lg p-3">
      <div className="flex items-center gap-2 mb-1">
        <span>{icon}</span>
        <span className="text-xs text-slate-400 font-medium">{label}</span>
      </div>
      <div className="text-lg font-bold text-white font-mono">
        {value < 1 ? value.toFixed(2) : value.toLocaleString("en-US", { maximumFractionDigits: 1 })}
        <span className="text-xs text-slate-500 ml-1">{unit}</span>
      </div>
    </div>
  );
}

// ─── Main Demo Component ───────────────────────────────────────────────

export function ImageTo3DDemo() {
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imageUrl, setImageUrl] = useState("");
  const [modelUrl, setModelUrl] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [materials, setMaterials] = useState<MaterialEstimate | null>(null);
  const [dimensions, setDimensions] = useState<Dimensions | null>(null);
  const [volumes, setVolumes] = useState<{ bounding_box_cf: number; bounding_box_cy: number } | null>(null);
  const [scaleHint, setScaleHint] = useState(10); // default 10 feet per unit
  const [clientBounds, setClientBounds] = useState<THREE.Box3 | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    setImageUrl("");
    setError(null);

    const reader = new FileReader();
    reader.onload = (ev) => setImagePreview(ev.target?.result as string);
    reader.readAsDataURL(file);
  }, []);

  const handleGenerate = useCallback(async () => {
    if (!imageFile && !imageUrl) {
      setError("Upload an image or provide a URL");
      return;
    }

    setGenerating(true);
    setError(null);
    setModelUrl(null);
    setMaterials(null);

    try {
      const body: Record<string, any> = { scaleHint };

      if (imageFile) {
        // Convert to base64
        const buffer = await imageFile.arrayBuffer();
        const base64 = Buffer.from(buffer).toString("base64");
        body.imageBase64 = base64;
        body.mimeType = imageFile.type;
      } else if (imageUrl) {
        body.imageUrl = imageUrl;
      }

      const res = await fetch("/api/3d/image-to-model", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.error || "Generation failed");
        return;
      }

      if (data.modelUrl) {
        setModelUrl(data.modelUrl);
      }
      if (data.estimatedMaterials) {
        setMaterials(data.estimatedMaterials);
      }
      if (data.dimensions) {
        setDimensions(data.dimensions);
      }
      if (data.volumes) {
        setVolumes(data.volumes);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setGenerating(false);
    }
  }, [imageFile, imageUrl, scaleHint]);

  // Recalculate volumes when client gets bounding box from GLB
  const handleBoundsCalculated = useCallback((box: THREE.Box3) => {
    setClientBounds(box);
    const size = box.getSize(new THREE.Vector3());
    const w = size.x * scaleHint;
    const h = size.y * scaleHint;
    const d = size.z * scaleHint;
    const volCf = w * h * d;
    const volCy = volCf / 27;
    setDimensions({ width: w, height: h, depth: d });
    setVolumes({ bounding_box_cf: volCf, bounding_box_cy: volCy });
    setMaterials({
      concrete: { volume_cf: volCf, volume_cy: volCy, estimated_cost: volCy * 185, weight_tons: volCy * 2 },
      rebar: { weight_lbs: volCy * 150, estimated_cost: volCy * 150 * 0.85 },
      formwork: { area_sf: (w * h * 2 + d * h * 2), estimated_cost: (w * h * 2 + d * h * 2) * 12 },
      total_estimated_cost: volCy * 185 + volCy * 150 * 0.85 + (w * h * 2 + d * h * 2) * 12,
    });
  }, [scaleHint]);

  return (
    <div className="space-y-6">
      {/* Upload Area */}
      <div className="bg-slate-900/50 border border-white/5 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
          📸 Image → 3D Model + Volume Calculator
        </h2>
        <p className="text-sm text-slate-400 mb-6">
          Upload a construction site photo to generate an interactive 3D model with automatic volume and material calculations.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Left: Upload */}
          <div className="space-y-4">
            <div
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-slate-700 hover:border-blue-500/50 rounded-xl p-8 text-center cursor-pointer transition-all group"
            >
              {imagePreview ? (
                <img src={imagePreview} alt="Preview" className="max-h-48 mx-auto rounded-lg object-contain" />
              ) : (
                <>
                  <div className="text-4xl mb-3">📷</div>
                  <p className="text-slate-300 font-medium group-hover:text-blue-300 transition-colors">
                    Click to upload a construction photo
                  </p>
                  <p className="text-xs text-slate-500 mt-1">JPG, PNG, WebP up to 10MB</p>
                </>
              )}
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleFileSelect}
              className="hidden"
            />

            <div className="text-center text-xs text-slate-500">— or —</div>

            <input
              type="text"
              placeholder="Paste image URL..."
              value={imageUrl}
              onChange={(e) => { setImageUrl(e.target.value); setImageFile(null); setImagePreview(null); }}
              className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none"
            />

            {/* Scale hint */}
            <div className="flex items-center gap-3">
              <label className="text-xs text-slate-400 whitespace-nowrap">Scale (ft/unit):</label>
              <input
                type="number"
                value={scaleHint}
                onChange={(e) => setScaleHint(parseFloat(e.target.value) || 1)}
                className="w-24 px-3 py-1.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-white focus:border-blue-500 focus:outline-none"
                min={0.1}
                step={0.5}
              />
              <span className="text-xs text-slate-500">Adjust for real-world dimensions</span>
            </div>

            <button
              onClick={handleGenerate}
              disabled={generating || (!imageFile && !imageUrl)}
              className="w-full px-4 py-3 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            >
              {generating ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  Generating 3D Model...
                </>
              ) : (
                <>🧊 Generate 3D Model</>
              )}
            </button>

            {error && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-lg px-4 py-2 text-sm text-red-400">
                {error}
              </div>
            )}
          </div>

          {/* Right: 3D Viewer */}
          <div className="h-[350px] sm:h-[400px] bg-slate-900 rounded-xl border border-slate-800 overflow-hidden relative touch-none">
            {modelUrl ? (
              <Canvas
                shadows
                dpr={[1, 2]}
                camera={{ fov: 45, near: 0.1, far: 100, position: [2, 2, 3] }}
                gl={{ antialias: true, alpha: false, powerPreference: "high-performance" }}
                onCreated={({ gl }) => {
                  gl.setClearColor("#0c1222");
                  gl.toneMapping = THREE.ACESFilmicToneMapping;
                }}
                style={{ touchAction: "none" }}
              >
                <ambientLight intensity={0.5} />
                <directionalLight position={[5, 10, 5]} intensity={1} castShadow />
                <Suspense fallback={<ModelFallback />}>
                  <GLBModel url={modelUrl} onBoundsCalculated={handleBoundsCalculated} />
                </Suspense>
                <ContactShadows position={[0, -0.5, 0]} opacity={0.3} scale={10} blur={2} />
                <Grid
                  position={[0, -0.5, 0]}
                  args={[20, 20]}
                  cellSize={0.5}
                  cellThickness={0.5}
                  cellColor="#1e3a5f"
                  sectionSize={2}
                  sectionThickness={1}
                  sectionColor="#2563eb"
                  fadeDistance={15}
                />
                <OrbitControls makeDefault enableDamping dampingFactor={0.05} />
                <Environment preset="city" />
              </Canvas>
            ) : (
              <div className="h-full flex items-center justify-center">
                <div className="text-center">
                  <div className="text-5xl mb-3 opacity-30">🧊</div>
                  <p className="text-slate-500 text-sm">3D model will appear here</p>
                </div>
              </div>
            )}

            {modelUrl && (
              <div className="absolute bottom-2 left-2 text-xs text-slate-500 bg-slate-900/80 rounded px-2 py-1 backdrop-blur-sm">
                <span className="hidden sm:inline">🖱️ Orbit · Scroll zoom · </span>
                <span className="sm:hidden">👆 Touch orbit · </span>
                Tripo3D v2.5
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Volume & Material Calculations */}
      {(dimensions || materials) && (
        <div className="bg-slate-900/50 border border-white/5 rounded-xl p-6 space-y-6">
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            📐 Volume & Material Estimates
          </h3>

          {/* Dimensions */}
          {dimensions && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <VolumeCard icon="↔️" label="Width" value={dimensions.width} unit="ft" />
              <VolumeCard icon="↕️" label="Height" value={dimensions.height} unit="ft" />
              <VolumeCard icon="↗️" label="Depth" value={dimensions.depth} unit="ft" />
              <VolumeCard icon="📦" label="Volume" value={volumes?.bounding_box_cy || 0} unit="CY" />
            </div>
          )}

          {/* Material Breakdown */}
          {materials && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {/* Concrete */}
                <div className="bg-slate-800/40 border border-slate-700 rounded-xl p-4">
                  <div className="flex items-center gap-2 mb-3">
                    <div className="w-8 h-8 bg-slate-600 rounded-lg flex items-center justify-center text-lg">🧱</div>
                    <div>
                      <p className="text-sm font-semibold text-white">Concrete</p>
                      <p className="text-xs text-slate-500">{materials.concrete.volume_cy.toFixed(1)} CY @ $185/CY</p>
                    </div>
                  </div>
                  <p className="text-xl font-bold text-white font-mono">{formatCurrency(materials.concrete.estimated_cost)}</p>
                  <p className="text-xs text-slate-500 mt-1">{materials.concrete.weight_tons.toFixed(1)} tons</p>
                </div>

                {/* Rebar */}
                <div className="bg-slate-800/40 border border-slate-700 rounded-xl p-4">
                  <div className="flex items-center gap-2 mb-3">
                    <div className="w-8 h-8 bg-blue-600/20 rounded-lg flex items-center justify-center text-lg">🔩</div>
                    <div>
                      <p className="text-sm font-semibold text-white">Rebar</p>
                      <p className="text-xs text-slate-500">{materials.rebar.weight_lbs.toLocaleString()} lbs @ $0.85/lb</p>
                    </div>
                  </div>
                  <p className="text-xl font-bold text-white font-mono">{formatCurrency(materials.rebar.estimated_cost)}</p>
                </div>

                {/* Formwork */}
                <div className="bg-slate-800/40 border border-slate-700 rounded-xl p-4">
                  <div className="flex items-center gap-2 mb-3">
                    <div className="w-8 h-8 bg-amber-600/20 rounded-lg flex items-center justify-center text-lg">🪵</div>
                    <div>
                      <p className="text-sm font-semibold text-white">Formwork</p>
                      <p className="text-xs text-slate-500">{materials.formwork.area_sf.toFixed(0)} SF @ $12/SF</p>
                    </div>
                  </div>
                  <p className="text-xl font-bold text-white font-mono">{formatCurrency(materials.formwork.estimated_cost)}</p>
                </div>
              </div>

              {/* Total */}
              <div className="bg-blue-600/10 border border-blue-500/30 rounded-xl p-4 flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-300">Estimated Material Cost</p>
                  <p className="text-xs text-slate-500">Concrete + Rebar + Formwork</p>
                </div>
                <p className="text-2xl font-bold text-blue-400 font-mono">{formatCurrency(materials.total_estimated_cost)}</p>
              </div>

              <p className="text-xs text-slate-500 italic">
                💡 Adjust the scale factor to match real-world dimensions. Volumes are calculated from the 3D model bounding box.
                Pricing reflects 2025-2026 US national averages — verify with local quotes.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
