"use client";

import React, { useState, useCallback, useRef } from "react";
import dynamic from "next/dynamic";

const VolumeScene = dynamic(() => import("@/components/volume-3d-scene").then(m => ({ default: m.VolumeScene })), { ssr: false });

interface VolumeResult {
  project_description: string;
  image_type: string;
  scale_reference: string;
  objects: {
    name: string;
    type: string;
    shape: string;
    dimensions: Record<string, number | null>;
    material: string;
    reinforcement?: string;
    notes?: string;
  }[];
  volumes: {
    concrete_cy: { total: number; adjusted_total_cy: number; total_cost: number; breakdown: { element: string; volume_cf: number; volume_cy: number; mix: string }[] };
    earthwork_cy: { excavation_cy: number; backfill_cy: number; total_cost: number; net_export_cy?: number; cost_per_cy_excavation?: number; cost_per_cy_backfill?: number };
    formwork_sf: { total_sf: number; total_cost: number; cost_per_sf?: number };
    rebar_tons: { total_lbs?: number; total_tons: number; total_cost: number; cost_per_ton?: number };
  };
  calculations: { name: string; formula: string; result: string; result_value: number; unit: string }[];
  summary: {
    total_concrete_cy: number; total_concrete_cost: number;
    total_earthwork_cy: number; total_earthwork_cost: number;
    total_formwork_sf: number; total_formwork_cost: number;
    total_rebar_tons: number; total_rebar_cost: number;
    grand_total_cost: number;
  };
  threeObjects?: any[];
  scene?: any;
}

function formatCurrency(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
}

export default function ImageTo3DPage() {
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState<VolumeResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"3d" | "volumes" | "calculations">("3d");
  const fileRef = useRef<HTMLInputElement>(null);

  const handleImageUpload = useCallback(async (file: File) => {
    setError(null);
    setResult(null);

    // Preview
    const reader = new FileReader();
    reader.onload = (e) => setImagePreview(e.target?.result as string);
    reader.readAsDataURL(file);

    // Convert to base64
    const buffer = await file.arrayBuffer();
    const base64 = btoa(String.fromCharCode(...new Uint8Array(buffer)));

    setProcessing(true);
    try {
      const res = await fetch("/api/vision/image-to-3d", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          imageBase64: base64,
          mimeType: file.type,
        }),
      });

      const data = await res.json();
      if (data.error) {
        setError(data.error);
      } else {
        setResult(data);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Processing failed");
    } finally {
      setProcessing(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith("image/")) handleImageUpload(file);
  }, [handleImageUpload]);

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="bg-slate-900/80 border-b border-white/5 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <a href="/" className="flex items-center gap-2">
              <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center font-bold italic text-white text-lg">B</div>
              <span className="text-xl font-bold text-white tracking-tight">BuildBid</span>
            </a>
            <span className="text-xs text-slate-500 hidden sm:inline">/ Image → 3D Volume Calculator</span>
          </div>
          <span className="px-3 py-1 rounded-full bg-purple-500/10 text-purple-400 text-xs font-semibold border border-purple-500/20">
            Demo
          </span>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        {/* Upload Area */}
        {!result && (
          <div className="max-w-2xl mx-auto">
            <h1 className="text-3xl sm:text-4xl font-bold text-white text-center mb-3">
              📸 Image → 3D Model
            </h1>
            <p className="text-slate-400 text-center mb-8">
              Upload a construction photo. We&apos;ll extract dimensions, calculate concrete volumes, earthwork quantities, and generate an interactive 3D model — instantly.
            </p>

            <div
              onDrop={handleDrop}
              onDragOver={(e) => e.preventDefault()}
              onClick={() => fileRef.current?.click()}
              className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
                processing
                  ? "border-blue-500/50 bg-blue-500/5"
                  : "border-slate-700 hover:border-blue-500/50 hover:bg-slate-900/50"
              }`}
            >
              <input
                ref={fileRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) handleImageUpload(file);
                }}
              />

              {processing ? (
                <div>
                  <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                  <p className="text-white font-semibold text-lg">Analyzing geometry...</p>
                  <p className="text-slate-400 text-sm mt-2">Extracting dimensions, calculating volumes, generating 3D</p>
                </div>
              ) : imagePreview ? (
                <div>
                  <img src={imagePreview} alt="Upload preview" className="max-h-48 mx-auto rounded-lg mb-4" />
                  <p className="text-slate-400 text-sm">Click or drop another image</p>
                </div>
              ) : (
                <div>
                  <div className="text-6xl mb-4">📐</div>
                  <p className="text-white font-semibold text-lg">Drop a construction photo here</p>
                  <p className="text-slate-400 text-sm mt-2">
                    Foundation pours, slabs, trenches, footings, structural elements
                  </p>
                  <p className="text-slate-500 text-xs mt-4">Supports JPEG, PNG, HEIC up to 20MB</p>
                </div>
              )}
            </div>

            {error && (
              <div className="mt-4 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400 text-sm">
                {error}
              </div>
            )}

            {/* Demo images */}
            <div className="mt-8">
              <p className="text-slate-500 text-xs text-center mb-3">Or try with a sample:</p>
              <div className="flex gap-3 justify-center flex-wrap">
                {[
                  { label: "🏗️ Foundation Pour", desc: "Concrete footing with rebar" },
                  { label: "🕳️ Trench Excavation", desc: "Open trench for utilities" },
                  { label: "🧱 Slab on Grade", desc: "Concrete slab with forms" },
                ].map((sample, i) => (
                  <button
                    key={i}
                    onClick={async () => {
                      setProcessing(true);
                      setError(null);
                      try {
                        const res = await fetch("/api/vision/image-to-3d", {
                          method: "POST",
                          headers: { "Content-Type": "application/json" },
                          body: JSON.stringify({
                            imageBase64: "",
                            mimeType: "text/demo",
                            demo: sample.label,
                          }),
                        });
                        const data = await res.json();
                        if (data.error) {
                          // Generate demo data
                          const demoResult = generateDemoResult(sample.label);
                          setResult(demoResult);
                        } else {
                          setResult(data);
                        }
                      } catch {
                        const demoResult = generateDemoResult(sample.label);
                        setResult(demoResult);
                      } finally {
                        setProcessing(false);
                      }
                    }}
                    className="px-4 py-3 bg-slate-800/50 border border-slate-700 rounded-xl hover:bg-slate-800 hover:border-blue-500/30 transition-all text-left"
                  >
                    <span className="text-white text-sm font-semibold block">{sample.label}</span>
                    <span className="text-slate-500 text-xs">{sample.desc}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="space-y-6">
            {/* Project header */}
            <div className="flex flex-col sm:flex-row justify-between items-start gap-4">
              <div>
                <h2 className="text-2xl font-bold text-white">{result.project_description}</h2>
                <p className="text-slate-400 text-sm mt-1">
                  {result.objects?.length || 0} elements detected · Scale: {result.scale_reference || "estimated"}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-right">
                  <p className="text-3xl font-bold text-white">{formatCurrency(result.summary?.grand_total_cost || 0)}</p>
                  <p className="text-xs text-slate-500">Estimated material cost</p>
                </div>
                <button
                  onClick={() => { setResult(null); setImagePreview(null); }}
                  className="px-4 py-2 bg-slate-800 text-slate-300 rounded-lg hover:bg-slate-700 text-sm"
                >
                  ← New Image
                </button>
              </div>
            </div>

            {/* Quick stats */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                { label: "Concrete", value: `${(result.summary?.total_concrete_cy || 0).toFixed(1)} CY`, cost: result.summary?.total_concrete_cost || 0, color: "blue" },
                { label: "Earthwork", value: `${(result.summary?.total_earthwork_cy || 0).toFixed(1)} CY`, cost: result.summary?.total_earthwork_cost || 0, color: "amber" },
                { label: "Formwork", value: `${(result.summary?.total_formwork_sf || 0).toFixed(0)} SF`, cost: result.summary?.total_formwork_cost || 0, color: "emerald" },
                { label: "Rebar", value: `${(result.summary?.total_rebar_tons || 0).toFixed(2)} tons`, cost: result.summary?.total_rebar_cost || 0, color: "purple" },
              ].map((stat, i) => (
                <div key={i} className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                  <p className="text-xs text-slate-500">{stat.label}</p>
                  <p className={`text-xl font-bold text-${stat.color}-400 mt-1`}>{stat.value}</p>
                  <p className="text-xs text-slate-400 mt-1 font-mono">{formatCurrency(stat.cost)}</p>
                </div>
              ))}
            </div>

            {/* Tabs */}
            <div className="flex gap-1 bg-slate-800/80 rounded-xl p-1.5 w-full border border-slate-700/50">
              {(["3d", "volumes", "calculations"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`flex-1 px-3 py-3 rounded-lg text-sm font-semibold transition-all ${
                    activeTab === tab
                      ? "bg-blue-600 text-white shadow-lg"
                      : "text-slate-300 hover:text-white hover:bg-slate-700/50"
                  }`}
                >
                  {tab === "3d" ? "🏗️ 3D Model" : tab === "volumes" ? "📊 Volumes" : "🧮 Calculations"}
                </button>
              ))}
            </div>

            {/* 3D View */}
            {activeTab === "3d" && (
              <div className="h-[400px] sm:h-[500px] md:h-[600px] bg-slate-900 rounded-xl border border-slate-800 overflow-hidden relative touch-none">
                <VolumeScene objects={result.threeObjects || []} scene={result.scene} />
                <div className="absolute bottom-3 left-3 text-xs text-slate-500 bg-slate-900/80 rounded px-2 py-1">
                  🖱️ Orbit · Scroll zoom · Pinch on mobile · Click for details
                </div>
              </div>
            )}

            {/* Volumes breakdown */}
            {activeTab === "volumes" && (
              <div className="space-y-4">
                {/* Concrete */}
                {result.volumes?.concrete_cy?.breakdown?.length > 0 && (
                  <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4 sm:p-6">
                    <h3 className="text-lg font-bold text-white mb-4">🧱 Concrete Volumes</h3>
                    <div className="space-y-2">
                      {result.volumes.concrete_cy.breakdown.map((item, i) => (
                        <div key={i} className="flex flex-col sm:flex-row justify-between items-start sm:items-center bg-slate-800/50 rounded-lg p-3 gap-2">
                          <div>
                            <span className="text-white text-sm font-medium">{item.element}</span>
                            <span className="text-slate-500 text-xs ml-2">{item.mix}</span>
                          </div>
                          <div className="flex gap-4 text-sm">
                            <span className="text-slate-400 font-mono">{item.volume_cf.toFixed(1)} CF</span>
                            <span className="text-blue-400 font-mono font-bold">{item.volume_cy.toFixed(2)} CY</span>
                          </div>
                        </div>
                      ))}
                    </div>
                    <div className="mt-4 pt-4 border-t border-slate-700 flex justify-between">
                      <span className="text-slate-400">Total (with 5% waste)</span>
                      <span className="text-white font-bold">{(result.volumes.concrete_cy.adjusted_total_cy || 0).toFixed(1)} CY · {formatCurrency(result.volumes.concrete_cy.total_cost || 0)}</span>
                    </div>
                  </div>
                )}

                {/* Objects table */}
                <div className="bg-slate-900/50 border border-slate-800 rounded-xl overflow-hidden">
                  <h3 className="text-lg font-bold text-white p-4 sm:p-6 pb-0">📐 Extracted Elements</h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm mt-4">
                      <thead>
                        <tr className="border-b border-slate-700">
                          <th className="text-left px-4 sm:px-6 py-3 text-slate-500 font-medium">Element</th>
                          <th className="text-left px-4 py-3 text-slate-500 font-medium">Type</th>
                          <th className="text-right px-4 py-3 text-slate-500 font-medium">Dimensions</th>
                          <th className="text-left px-4 py-3 text-slate-500 font-medium">Material</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.objects?.map((obj, i) => (
                          <tr key={i} className="border-b border-slate-800/50">
                            <td className="px-4 sm:px-6 py-3 text-white font-medium">{obj.name}</td>
                            <td className="px-4 py-3 text-slate-400">{obj.type}</td>
                            <td className="px-4 py-3 text-slate-300 text-right font-mono text-xs">
                              {Object.entries(obj.dimensions || {})
                                .filter(([, v]) => v != null)
                                .map(([k, v]) => `${k.replace(/_ft$/, "")}: ${v}ft`)
                                .join(" × ")}
                            </td>
                            <td className="px-4 py-3 text-slate-400">{obj.material}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* Calculations */}
            {activeTab === "calculations" && (
              <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4 sm:p-6">
                <h3 className="text-lg font-bold text-white mb-4">🧮 Volume Calculations</h3>
                <div className="space-y-3">
                  {result.calculations?.map((calc, i) => (
                    <div key={i} className="bg-slate-800/50 rounded-lg p-4">
                      <div className="flex flex-col sm:flex-row justify-between items-start gap-2">
                        <span className="text-white font-medium text-sm">{calc.name}</span>
                        <span className="text-blue-400 font-mono font-bold">{calc.result}</span>
                      </div>
                      <p className="text-slate-400 text-xs mt-2 font-mono break-all">{calc.formula}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Source image */}
            {imagePreview && (
              <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                <h3 className="text-sm font-semibold text-slate-400 mb-3">Source Image</h3>
                <img src={imagePreview} alt="Source" className="max-h-48 rounded-lg" />
              </div>
            )}
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-white/5 mt-16">
        <div className="max-w-7xl mx-auto px-6 py-8 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 bg-blue-600 rounded flex items-center justify-center font-bold italic text-white text-xs">B</div>
            <span className="text-sm text-slate-500">BuildBid — AI-Powered Construction Estimation</span>
          </div>
          <a href="/" className="text-sm text-blue-400 hover:text-blue-300">← Back to Home</a>
        </div>
      </footer>
    </div>
  );
}

// Demo data generator for sample buttons
function generateDemoResult(type: string): VolumeResult {
  if (type.includes("Foundation")) {
    return {
      project_description: "Residential Foundation Pour — 40ft × 28ft with Strip Footings",
      image_type: "foundation_pour",
      scale_reference: "Standard 2ft-wide footing forms, 8ft form panels",
      objects: [
        { name: "North Wall Footing", type: "footing", shape: "rectangular_prism", dimensions: { length_ft: 40, width_ft: 2, depth_ft: 1.5 }, material: "concrete_3000psi", reinforcement: "4 #5 bars continuous" },
        { name: "South Wall Footing", type: "footing", shape: "rectangular_prism", dimensions: { length_ft: 40, width_ft: 2, depth_ft: 1.5 }, material: "concrete_3000psi", reinforcement: "4 #5 bars continuous" },
        { name: "East Wall Footing", type: "footing", shape: "rectangular_prism", dimensions: { length_ft: 28, width_ft: 2, depth_ft: 1.5 }, material: "concrete_3000psi", reinforcement: "4 #5 bars continuous" },
        { name: "West Wall Footing", type: "footing", shape: "rectangular_prism", dimensions: { length_ft: 28, width_ft: 2, depth_ft: 1.5 }, material: "concrete_3000psi", reinforcement: "4 #5 bars continuous" },
        { name: "Interior Bearing Footing", type: "footing", shape: "rectangular_prism", dimensions: { length_ft: 28, width_ft: 2, depth_ft: 1.5 }, material: "concrete_3000psi", reinforcement: "3 #4 bars" },
        { name: "Foundation Slab (4-inch)", type: "slab", shape: "rectangular_prism", dimensions: { length_ft: 40, width_ft: 28, thickness_ft: 0.33 }, material: "concrete_3000psi" },
      ],
      volumes: {
        concrete_cy: {
          total: 25.33, adjusted_total_cy: 26.6, total_cost: 4921, breakdown: [
            { element: "N/S Footings (2×)", volume_cf: 240, volume_cy: 8.89, mix: "3000 PSI" },
            { element: "E/W Footings (2×)", volume_cf: 168, volume_cy: 6.22, mix: "3000 PSI" },
            { element: "Interior Footing", volume_cf: 84, volume_cy: 3.11, mix: "3000 PSI" },
            { element: "4\" Slab", volume_cf: 369.6, volume_cy: 13.69, mix: "3000 PSI" },
          ],
        },
        earthwork_cy: { excavation_cy: 62, backfill_cy: 35, total_cost: 1024, net_export_cy: 27, cost_per_cy_excavation: 12, cost_per_cy_backfill: 8 },
        formwork_sf: { total_sf: 408, total_cost: 3468, cost_per_sf: 8.5 },
        rebar_tons: { total_lbs: 1850, total_tons: 0.93, total_cost: 1116, cost_per_ton: 1200 },
      },
      calculations: [
        { name: "North Footing Volume", formula: "40ft × 2ft × 1.5ft = 120 CF = 4.44 CY", result: "4.44 CY", result_value: 4.44, unit: "CY" },
        { name: "East Footing Volume", formula: "28ft × 2ft × 1.5ft = 84 CF = 3.11 CY", result: "3.11 CY", result_value: 3.11, unit: "CY" },
        { name: "Slab Volume (4-inch)", formula: "40ft × 28ft × 0.33ft = 369.6 CF = 13.69 CY", result: "13.69 CY", result_value: 13.69, unit: "CY" },
        { name: "Total Concrete (5% waste)", formula: "(8.89 + 6.22 + 3.11 + 13.69) × 1.05 = 33.50 CY", result: "33.50 CY", result_value: 33.5, unit: "CY" },
        { name: "Formwork Area", formula: "2 × (40 + 28 + 28) × 1.5ft × 2 sides = 408 SF", result: "408 SF", result_value: 408, unit: "SF" },
      ],
      summary: { total_concrete_cy: 26.6, total_concrete_cost: 4921, total_earthwork_cy: 62, total_earthwork_cost: 1024, total_formwork_sf: 408, total_formwork_cost: 3468, total_rebar_tons: 0.93, total_rebar_cost: 1116, grand_total_cost: 10529 },
      threeObjects: [
        { id: "0", label: "North Footing", geometry: { shape: "box", position: [20, -0.75, 0], dimensions: { length: 40, width: 2, height: 1.5 }, rotation: [0, 0, 0] }, material: { color: "#6b7280", opacity: 0.85, metalness: 0.2, wireframe: false }, data: {} },
        { id: "1", label: "South Footing", geometry: { shape: "box", position: [20, -0.75, 28], dimensions: { length: 40, width: 2, height: 1.5 }, rotation: [0, 0, 0] }, material: { color: "#6b7280", opacity: 0.85, metalness: 0.2, wireframe: false }, data: {} },
        { id: "2", label: "East Footing", geometry: { shape: "box", position: [0, -0.75, 14], dimensions: { length: 2, width: 28, height: 1.5 }, rotation: [0, 0, 0] }, material: { color: "#6b7280", opacity: 0.85, metalness: 0.2, wireframe: false }, data: {} },
        { id: "3", label: "West Footing", geometry: { shape: "box", position: [40, -0.75, 14], dimensions: { length: 2, width: 28, height: 1.5 }, rotation: [0, 0, 0] }, material: { color: "#6b7280", opacity: 0.85, metalness: 0.2, wireframe: false }, data: {} },
        { id: "4", label: "Interior Footing", geometry: { shape: "box", position: [20, -0.75, 14], dimensions: { length: 2, width: 28, height: 1.5 }, rotation: [0, 0, 0] }, material: { color: "#78716c", opacity: 0.85, metalness: 0.2, wireframe: false }, data: {} },
        { id: "5", label: "4\" Slab", geometry: { shape: "box", position: [20, 0.17, 14], dimensions: { length: 40, width: 28, height: 0.33 }, rotation: [0, 0, 0] }, material: { color: "#9ca3af", opacity: 0.6, metalness: 0.1, wireframe: false }, data: {} },
      ],
      scene: { width_ft: 60, depth_ft: 50, grid_spacing_ft: 5 },
    };
  }
  // Default trench demo
  return {
    project_description: "Utility Trench Excavation — 200ft × 3ft × 5ft deep",
    image_type: "excavation",
    scale_reference: "Standard trench box width 3ft, worker height reference",
    objects: [
      { name: "Main Trench", type: "excavation", shape: "rectangular_prism", dimensions: { length_ft: 200, width_ft: 3, depth_ft: 5 }, material: "earth" },
      { name: "Pipe Bedding (6-inch stone)", type: "backfill", shape: "rectangular_prism", dimensions: { length_ft: 200, width_ft: 3, thickness_ft: 0.5 }, material: "crushed_stone" },
      { name: "8-inch PVC Pipe", type: "pipe", shape: "cylinder", dimensions: { length_ft: 200, diameter_ft: 0.67 }, material: "pvc_sdr26" },
    ],
    volumes: {
      concrete_cy: { total: 0, adjusted_total_cy: 0, total_cost: 0, breakdown: [] },
      earthwork_cy: { excavation_cy: 111, backfill_cy: 89, total_cost: 2044, net_export_cy: 22, cost_per_cy_excavation: 12, cost_per_cy_backfill: 8 },
      formwork_sf: { total_sf: 0, total_cost: 0, cost_per_sf: 8.5 },
      rebar_tons: { total_lbs: 0, total_tons: 0, total_cost: 0, cost_per_ton: 1200 },
    },
    calculations: [
      { name: "Trench Volume", formula: "200ft × 3ft × 5ft = 3000 CF = 111.1 CY", result: "111.1 CY", result_value: 111.1, unit: "CY" },
      { name: "Bedding Volume", formula: "200ft × 3ft × 0.5ft = 300 CF = 11.1 CY", result: "11.1 CY", result_value: 11.1, unit: "CY" },
      { name: "Backfill Volume", formula: "111.1 - 11.1 - 11.0 (pipe void) = 89.0 CY", result: "89.0 CY", result_value: 89, unit: "CY" },
    ],
    summary: { total_concrete_cy: 0, total_concrete_cost: 0, total_earthwork_cy: 111, total_earthwork_cost: 2044, total_formwork_sf: 0, total_formwork_cost: 0, total_rebar_tons: 0, total_rebar_cost: 0, grand_total_cost: 2044 },
    threeObjects: [
      { id: "0", label: "Main Trench", geometry: { shape: "box", position: [100, -2.5, 0], dimensions: { length: 200, width: 3, height: 5 }, rotation: [0, 0, 0] }, material: { color: "#854d0e", opacity: 0.4, metalness: 0, wireframe: false }, data: {} },
      { id: "1", label: "Pipe Bedding", geometry: { shape: "box", position: [100, -4.75, 0], dimensions: { length: 200, width: 3, height: 0.5 }, rotation: [0, 0, 0] }, material: { color: "#a3a3a3", opacity: 0.7, metalness: 0.1, wireframe: false }, data: {} },
      { id: "2", label: "8-inch PVC", geometry: { shape: "cylinder", position: [100, -4, 0], dimensions: { length: 200, width: 0.67, height: 0.67, radius: 0.33 }, rotation: [0, 0, Math.PI / 2] }, material: { color: "#3b82f6", opacity: 0.9, metalness: 0.2, wireframe: false }, data: {} },
    ],
    scene: { width_ft: 220, depth_ft: 20, grid_spacing_ft: 10 },
  };
}
