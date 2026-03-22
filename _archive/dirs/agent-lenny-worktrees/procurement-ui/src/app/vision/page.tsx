"use client";

import React, { useState, useCallback } from "react";
import dynamic from "next/dynamic";
import { generateSampleHouse } from "@/components/three-d-viewer";

// Dynamic import to avoid SSR issues with Three.js
const FloorPlan3DViewer = dynamic(
  () =>
    import("@/components/three-d-viewer").then((m) => m.FloorPlan3DViewer),
  { ssr: false, loading: () => <div className="h-[500px] bg-gray-100 rounded-lg flex items-center justify-center text-gray-500">Loading 3D viewer...</div> }
);

const Site3DViewer = dynamic(
  () =>
    import("@/components/site-3d-viewer").then((m) => m.Site3DViewer),
  { ssr: false, loading: () => <div className="h-[500px] bg-gray-900 rounded-lg flex items-center justify-center text-gray-400">Loading 3D viewer...</div> }
);

export default function Vision3DPage() {
  const [activeTab, setActiveTab] = useState<"floorplan" | "photo" | "text" | "site">("floorplan");
  const [loading, setLoading] = useState(false);
  const [floorPlanData, setFloorPlanData] = useState<{ walls: any[]; rooms: any[] } | null>(null);
  const [textPrompt, setTextPrompt] = useState("3-bedroom ranch, 2400 sq ft, open concept kitchen and living room, attached 2-car garage, master suite with walk-in closet");

  // Generate sample data for demo
  const sampleHouse = generateSampleHouse();

  const handleFileUpload = useCallback(async (file: File) => {
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch("/api/vision/floorplan", {
        method: "POST",
        body: formData,
      });

      if (res.ok) {
        const data = await res.json();
        setFloorPlanData(data.viewer3D);
      } else {
        alert("Failed to analyze floor plan. Check API key.");
      }
    } catch (err) {
      console.error(err);
      alert("Error processing image");
    }
    setLoading(false);
  }, []);

  const handleTextGenerate = useCallback(async () => {
    setLoading(true);
    try {
      // Use agent to generate floor plan from description
      const res = await fetch("/api/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: `Generate a floor plan layout for: ${textPrompt}. 
          Return a JSON with walls and rooms arrays suitable for a 3D viewer.
          Walls need: start [x,y], end [x,y], height (2.7m default), thickness (0.15m default).
          Rooms need: position [x,y] (center), name, area (sq ft).
          All measurements in meters. Use realistic proportions.`,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        // Try to parse floor plan from agent reply
        const jsonMatch = data.reply?.match(/\{[\s\S]*\}/);
        if (jsonMatch) {
          const parsed = JSON.parse(jsonMatch[0]);
          setFloorPlanData({
            walls: parsed.walls || [],
            rooms: parsed.rooms || [],
          });
        }
      }
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  }, [textPrompt]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="max-w-6xl mx-auto">
          <h1 className="text-2xl font-bold text-gray-900">
            🏗️ BuildBid 3D Vision
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Photo → 3D Model • Blueprint → Floor Plan • Text → CAD
          </p>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* Tab Navigation */}
        <div className="flex gap-1 bg-gray-200 rounded-lg p-1 mb-6 max-w-lg">
          {[
            { id: "floorplan" as const, label: "📐 Blueprint → 3D", icon: "📐" },
            { id: "site" as const, label: "🗺️ Site → 3D", icon: "🗺️" },
            { id: "photo" as const, label: "📸 Photo → 3D", icon: "📸" },
            { id: "text" as const, label: "💬 Text → Plan", icon: "💬" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 py-2 px-3 rounded-md text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? "bg-white text-gray-900 shadow-sm"
                  : "text-gray-600 hover:text-gray-900"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Blueprint → 3D Tab */}
        {activeTab === "floorplan" && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-semibold mb-4">Upload Blueprint</h2>
              <div className="flex gap-4 items-center">
                <label className="flex-1 border-2 border-dashed border-gray-300 rounded-lg p-8 text-center cursor-pointer hover:border-blue-500 transition-colors">
                  <input
                    type="file"
                    accept="image/*,.pdf"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) handleFileUpload(f);
                    }}
                  />
                  <div className="text-4xl mb-2">📄</div>
                  <p className="text-sm text-gray-600">
                    Drop a blueprint image here or click to upload
                  </p>
                  <p className="text-xs text-gray-400 mt-1">
                    PNG, JPG, or PDF
                  </p>
                </label>

                <div className="text-gray-400">or</div>

                <button
                  onClick={() => setFloorPlanData(sampleHouse)}
                  className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-medium"
                >
                  Load Sample House
                </button>
              </div>
            </div>

            {loading && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex items-center gap-3">
                <div className="animate-spin w-5 h-5 border-2 border-blue-600 border-t-transparent rounded-full" />
                <span className="text-blue-800 text-sm">
                  Analyzing blueprint with AI vision...
                </span>
              </div>
            )}

            {/* 3D Viewer */}
            <FloorPlan3DViewer
              walls={floorPlanData?.walls || sampleHouse.walls}
              rooms={floorPlanData?.rooms || sampleHouse.rooms}
              title={floorPlanData ? "Analyzed Floor Plan" : "Sample: 2,400 sq ft Ranch"}
              showMeasurements
            />

            {/* Generate Estimate Button */}
            {floorPlanData && (
              <div className="bg-green-50 border border-green-200 rounded-lg p-4 flex items-center justify-between">
                <div>
                  <h3 className="font-medium text-green-800">
                    Floor plan detected! {floorPlanData.rooms?.length || 0} rooms,{" "}
                    {floorPlanData.walls?.length || 0} wall segments
                  </h3>
                  <p className="text-sm text-green-600">
                    Ready to generate a cost estimate from this layout
                  </p>
                </div>
                <button className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 font-medium">
                  Generate Estimate →
                </button>
              </div>
            )}
          </div>
        )}

        {/* Site → 3D Tab */}
        {activeTab === "site" && (
          <SiteExtractionTab />
        )}

        {/* Photo → 3D Tab */}
        {activeTab === "photo" && (
          <PhotoTo3DTab />
        )}

        {/* Text → Plan Tab */}
        {activeTab === "text" && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-semibold mb-2">Describe Your Project</h2>
              <p className="text-sm text-gray-500 mb-4">
                Tell us what you're building. Our AI agent will generate a floor plan and 3D model.
              </p>

              <textarea
                value={textPrompt}
                onChange={(e) => setTextPrompt(e.target.value)}
                className="w-full h-32 border border-gray-300 rounded-lg p-3 text-sm resize-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="Describe the building: type, size, rooms, features..."
              />

              <div className="flex justify-between items-center mt-3">
                <div className="flex gap-2">
                  {[
                    "3-bed ranch, 2400 sqft",
                    "Commercial office, 5000 sqft",
                    "48\" manhole structure",
                  ].map((preset) => (
                    <button
                      key={preset}
                      onClick={() => setTextPrompt(preset)}
                      className="text-xs bg-gray-100 text-gray-600 px-3 py-1 rounded-full hover:bg-gray-200"
                    >
                      {preset}
                    </button>
                  ))}
                </div>

                <button
                  onClick={handleTextGenerate}
                  disabled={loading || !textPrompt.trim()}
                  className="px-6 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 font-medium disabled:opacity-50"
                >
                  {loading ? "Generating..." : "Generate 3D Plan →"}
                </button>
              </div>
            </div>

            {loading && (
              <div className="bg-purple-50 border border-purple-200 rounded-lg p-4 flex items-center gap-3">
                <div className="animate-spin w-5 h-5 border-2 border-purple-600 border-t-transparent rounded-full" />
                <span className="text-purple-800 text-sm">
                  AI agent designing your floor plan...
                </span>
              </div>
            )}

            <FloorPlan3DViewer
              walls={floorPlanData?.walls || sampleHouse.walls}
              rooms={floorPlanData?.rooms || sampleHouse.rooms}
              title={floorPlanData ? "AI-Generated Floor Plan" : "Sample Layout (generate yours above)"}
              showMeasurements
            />
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Site → 3D Polygon Extraction Tab ─────────────────────────────────

function SiteExtractionTab() {
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [extractedLots, setExtractedLots] = useState<any[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    setError(null);
    setExtractedLots(null);

    const reader = new FileReader();
    reader.onload = (ev) => setImagePreview(ev.target?.result as string);
    reader.readAsDataURL(file);
  }, []);

  const fileToBase64 = async (file: File): Promise<string> => {
    const buffer = await file.arrayBuffer();
    return btoa(String.fromCharCode(...new Uint8Array(buffer)));
  };

  const handleExtract = useCallback(async () => {
    if (!imageFile) return;
    setExtracting(true);
    setError(null);
    try {
      const base64 = await fileToBase64(imageFile);
      const res = await fetch("/api/vision/extract-3d", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ imageBase64: base64, mimeType: imageFile.type }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.error || "Extraction failed"); return; }
      const lots = Array.isArray(data.lots) ? data.lots : [];
      const normalized = lots.map((lot: any, idx: number) => ({
        ...lot,
        id: lot.id || `lot-${idx + 1}`,
        polygon: Array.isArray(lot.polygon) ? lot.polygon.map((point: any) => point) : [],
        x: lot.x ?? (lot.centroid?.[0] ?? idx * 20),
        z: lot.z ?? (lot.centroid?.[1] ?? idx * 12),
      }));
      setExtractedLots(normalized);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error");
    } finally {
      setExtracting(false);
    }
  }, [imageFile]);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-gray-200 p-6">
        <h2 className="text-lg font-semibold mb-2">🗺️ PDF Site Plan → Granular 3D Model</h2>
        <p className="text-sm text-gray-500 mb-4">
          Upload a site plan image or PDF. Our Gemini 3.1 Pro model will extract exact lot boundaries and generate a hierarchical 3D layout.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <label className="block border-2 border-dashed border-gray-300 rounded-lg p-6 text-center cursor-pointer hover:border-blue-500 transition-colors">
            <input type="file" accept="image/*,.pdf" className="hidden" onChange={handleFileSelect} />
            {imagePreview ? (
              <img src={imagePreview} alt="Preview" className="max-h-48 mx-auto rounded-lg object-contain" />
            ) : (
              <>
                <div className="text-4xl mb-2">🗺️</div>
                <p className="text-sm text-gray-600">Upload Site Plan</p>
                <p className="text-xs text-gray-400 mt-1">Extract Lot 1, 2, 3... with exact polygons</p>
              </>
            )}
          </label>

          <div className="flex flex-col gap-3 justify-center">
            <button
              onClick={handleExtract}
              disabled={!imageFile || extracting}
              className="w-full px-4 py-3 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-all flex items-center justify-center gap-2"
            >
              {extracting ? (
                <><div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" /> Extracting Polygons...</>
              ) : "🚀 Extract & Generate 3D"}
            </button>
          </div>
        </div>
        {error && <div className="mt-4 bg-red-50 border border-red-200 rounded-lg px-4 py-2 text-sm text-red-700">{error}</div>}
      </div>

      {(extractedLots || imageFile) && (
        <div className="bg-white rounded-xl border border-gray-200 overflow-hidden p-6">
           <Site3DViewer 
              lineItems={[]} 
              projectName="Extracted Site" 
              rooms={extractedLots || []} 
           />
        </div>
      )}
    </div>
  );
}

// ─── Photo → 3D + Concrete Quantity Tab ────────────────────────────────

function PhotoTo3DTab() {
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [generating3D, setGenerating3D] = useState(false);
  const [generatingQty, setGeneratingQty] = useState(false);
  const [modelUrl, setModelUrl] = useState<string | null>(null);
  const [quantities, setQuantities] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [thickness, setThickness] = useState(4);
  const [wastePercent, setWastePercent] = useState(10);
  const [modelDimensions, setModelDimensions] = useState<any>(null);

  const handleFileSelect = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    setError(null);
    setModelUrl(null);
    setQuantities(null);

    const reader = new FileReader();
    reader.onload = (ev) => setImagePreview(ev.target?.result as string);
    reader.readAsDataURL(file);
  }, []);

  const fileToBase64 = async (file: File): Promise<string> => {
    const buffer = await file.arrayBuffer();
    return btoa(String.fromCharCode(...new Uint8Array(buffer)));
  };

  const handleGenerate3D = useCallback(async () => {
    if (!imageFile) return;
    setGenerating3D(true);
    setError(null);
    try {
      const base64 = await fileToBase64(imageFile);
      const res = await fetch("/api/3d/image-to-model", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ imageBase64: base64, mimeType: imageFile.type, scaleHint: 10 }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.error || "3D generation failed"); return; }
      if (data.modelUrl) setModelUrl(data.modelUrl);
      if (data.dimensions) setModelDimensions(data.dimensions);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error");
    } finally {
      setGenerating3D(false);
    }
  }, [imageFile]);

  const handleQuantities = useCallback(async () => {
    if (!imageFile) return;
    setGeneratingQty(true);
    setError(null);
    try {
      const base64 = await fileToBase64(imageFile);
      const res = await fetch("/api/3d/quantities", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ imageBase64: base64, mimeType: imageFile.type, thickness, wastePercent }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.error || "Quantity estimation failed"); return; }
      setQuantities(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error");
    } finally {
      setGeneratingQty(false);
    }
  }, [imageFile, thickness, wastePercent]);

  const formatCurrency = (n: number) => "$" + n.toLocaleString("en-US", { maximumFractionDigits: 0 });

  return (
    <div className="space-y-6">
      {/* Upload + Controls */}
      <div className="bg-white rounded-xl border border-gray-200 p-6">
        <h2 className="text-lg font-semibold mb-2">📸 Photo → 3D Model + Concrete Quantities</h2>
        <p className="text-sm text-gray-500 mb-4">
          Upload a construction photo. We&apos;ll generate an interactive 3D model and automatically calculate concrete volumes, rebar, and formwork estimates.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Upload */}
          <div>
            <label className="block border-2 border-dashed border-gray-300 rounded-lg p-6 text-center cursor-pointer hover:border-blue-500 transition-colors">
              <input type="file" accept="image/*" capture="environment" className="hidden" onChange={handleFileSelect} />
              {imagePreview ? (
                <img src={imagePreview} alt="Preview" className="max-h-48 mx-auto rounded-lg object-contain" />
              ) : (
                <>
                  <div className="text-4xl mb-2">📷</div>
                  <p className="text-sm text-gray-600">Take a photo or upload an image</p>
                  <p className="text-xs text-gray-400 mt-1">Foundation, slab, wall, footing, column — any concrete element</p>
                </>
              )}
            </label>

            {/* Quick settings */}
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-gray-500 font-medium">Slab Thickness</label>
                <select value={thickness} onChange={(e) => setThickness(parseInt(e.target.value))} className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg text-sm">
                  <option value={4}>4&quot;</option>
                  <option value={5}>5&quot;</option>
                  <option value={6}>6&quot;</option>
                  <option value={8}>8&quot;</option>
                  <option value={12}>12&quot;</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-gray-500 font-medium">Waste Factor</label>
                <select value={wastePercent} onChange={(e) => setWastePercent(parseInt(e.target.value))} className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg text-sm">
                  <option value={5}>5%</option>
                  <option value={10}>10%</option>
                  <option value={15}>15%</option>
                  <option value={20}>20%</option>
                </select>
              </div>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex flex-col gap-3 justify-center">
            <button
              onClick={handleGenerate3D}
              disabled={!imageFile || generating3D}
              className="w-full px-4 py-3 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-all flex items-center justify-center gap-2"
            >
              {generating3D ? (
                <><div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" /> Generating 3D Model (~30s)...</>
              ) : "🧊 Generate 3D Model"}
            </button>
            <button
              onClick={handleQuantities}
              disabled={!imageFile || generatingQty}
              className="w-full px-4 py-3 bg-emerald-600 text-white font-semibold rounded-lg hover:bg-emerald-700 disabled:opacity-50 transition-all flex items-center justify-center gap-2"
            >
              {generatingQty ? (
                <><div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" /> Analyzing Quantities...</>
              ) : "📐 Estimate Concrete Quantities"}
            </button>
            <button
              onClick={() => { handleGenerate3D(); handleQuantities(); }}
              disabled={!imageFile || generating3D || generatingQty}
              className="w-full px-4 py-3 bg-purple-600 text-white font-semibold rounded-lg hover:bg-purple-700 disabled:opacity-50 transition-all flex items-center justify-center gap-2"
            >
              🚀 Run Both
            </button>
          </div>
        </div>

        {error && (
          <div className="mt-4 bg-red-50 border border-red-200 rounded-lg px-4 py-2 text-sm text-red-700">{error}</div>
        )}
      </div>

      {/* 3D Model Viewer */}
      {modelUrl && (
        <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
          <div className="px-6 py-3 border-b border-gray-200 flex items-center justify-between">
            <span className="font-semibold text-gray-900">🧊 3D Reconstruction</span>
            <span className="text-xs text-gray-500">Tripo3D v2.5 · Interactive</span>
          </div>
          <div className="h-[400px] bg-gray-900">
            <iframe
              src={modelUrl}
              className="w-full h-full"
              title="3D Model"
              allow="autoplay; fullscreen"
              style={{ border: "none" }}
            />
          </div>
          {modelDimensions && (
            <div className="px-6 py-3 bg-gray-50 border-t border-gray-200 flex gap-6 text-sm">
              <span className="text-gray-600">W: <strong>{modelDimensions.width?.toFixed(1)} ft</strong></span>
              <span className="text-gray-600">H: <strong>{modelDimensions.height?.toFixed(1)} ft</strong></span>
              <span className="text-gray-600">D: <strong>{modelDimensions.depth?.toFixed(1)} ft</strong></span>
            </div>
          )}
        </div>
      )}

      {/* Concrete Quantity Results */}
      {quantities && (
        <div className="bg-white rounded-xl border border-gray-200 p-6 space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">📐 Concrete Quantity Takeoff</h3>
            <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full font-medium">AI-Estimated</span>
          </div>

          {/* Scene description */}
          {quantities.scene_description && (
            <p className="text-sm text-gray-600 bg-gray-50 rounded-lg p-3">{quantities.scene_description}</p>
          )}

          {/* Element breakdown */}
          {quantities.elements && quantities.elements.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="text-left py-2 px-3 text-gray-500 font-medium">Element</th>
                    <th className="text-right py-2 px-3 text-gray-500 font-medium">L × W × H (ft)</th>
                    <th className="text-right py-2 px-3 text-gray-500 font-medium">Vol (CY)</th>
                    <th className="text-right py-2 px-3 text-gray-500 font-medium">Formwork (SF)</th>
                    <th className="text-center py-2 px-3 text-gray-500 font-medium">Conf.</th>
                  </tr>
                </thead>
                <tbody>
                  {quantities.elements.map((el: any, idx: number) => (
                    <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-2 px-3">
                        <div className="font-medium text-gray-900">{el.type}</div>
                        <div className="text-xs text-gray-500">{el.description}</div>
                      </td>
                      <td className="py-2 px-3 text-right text-gray-700 font-mono text-xs">
                        {el.dimensions?.length_ft}×{el.dimensions?.width_ft}×{el.dimensions?.height_ft}
                      </td>
                      <td className="py-2 px-3 text-right font-semibold text-gray-900 font-mono">{el.volume_cy?.toFixed(1)}</td>
                      <td className="py-2 px-3 text-right text-gray-700 font-mono">{el.formwork_sf?.toLocaleString()}</td>
                      <td className="py-2 px-3 text-center">
                        <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-semibold ${
                          (el.confidence || 0) >= 0.8 ? "bg-green-100 text-green-700" :
                          (el.confidence || 0) >= 0.6 ? "bg-yellow-100 text-yellow-700" :
                          "bg-red-100 text-red-700"
                        }`}>{Math.round((el.confidence || 0) * 100)}%</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Summary totals */}
          {quantities.summary && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="bg-gray-50 rounded-lg p-3">
                <div className="text-xs text-gray-500">Total Concrete</div>
                <div className="text-xl font-bold text-gray-900">{quantities.summary.total_volume_cy_with_waste?.toFixed(1) || quantities.summary.total_volume_cy?.toFixed(1)} CY</div>
                <div className="text-xs text-gray-400">{wastePercent}% waste included</div>
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <div className="text-xs text-gray-500">Formwork</div>
                <div className="text-xl font-bold text-gray-900">{quantities.summary.total_formwork_sf?.toLocaleString()} SF</div>
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <div className="text-xs text-gray-500">Rebar</div>
                <div className="text-xl font-bold text-gray-900">{quantities.summary.total_rebar_lbs?.toLocaleString()} lbs</div>
              </div>
              <div className="bg-blue-50 rounded-lg p-3 border border-blue-200">
                <div className="text-xs text-blue-600 font-medium">Estimated Cost</div>
                <div className="text-xl font-bold text-blue-700">{formatCurrency(quantities.totalEstimatedCost || 0)}</div>
              </div>
            </div>
          )}

          {/* Cost breakdown */}
          {quantities.costs && (
            <div className="bg-gray-50 rounded-lg p-4 space-y-2">
              <h4 className="text-sm font-semibold text-gray-700 mb-2">Cost Breakdown</h4>
              {[
                { label: "Concrete", detail: `${quantities.costs.concrete.cy?.toFixed(1)} CY @ $185/CY`, cost: quantities.costs.concrete.total },
                { label: "Rebar", detail: `${quantities.costs.rebar.lbs?.toLocaleString()} lbs @ $0.85/lb`, cost: quantities.costs.rebar.total },
                { label: "Formwork", detail: `${quantities.costs.formwork.sf?.toLocaleString()} SF @ $12/SF`, cost: quantities.costs.formwork.total },
                { label: "Finishing", detail: `${quantities.costs.finishing?.sf?.toFixed(0)} SF @ $4.50/SF`, cost: quantities.costs.finishing?.total || 0 },
              ].map((item, i) => (
                <div key={i} className="flex items-center justify-between text-sm">
                  <div>
                    <span className="text-gray-700 font-medium">{item.label}</span>
                    <span className="text-gray-400 ml-2 text-xs">{item.detail}</span>
                  </div>
                  <span className="font-mono font-semibold text-gray-900">{formatCurrency(item.cost)}</span>
                </div>
              ))}
              <div className="border-t border-gray-300 pt-2 flex justify-between font-semibold">
                <span>Total Estimated</span>
                <span className="text-blue-700 font-mono">{formatCurrency(quantities.totalEstimatedCost || 0)}</span>
              </div>
            </div>
          )}

          {/* Assumptions */}
          {quantities.assumptions && quantities.assumptions.length > 0 && (
            <div className="text-xs text-gray-500 space-y-1">
              <p className="font-medium text-gray-600">Assumptions:</p>
              <ul className="list-disc pl-4 space-y-0.5">
                {quantities.assumptions.map((a: string, i: number) => <li key={i}>{a}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
