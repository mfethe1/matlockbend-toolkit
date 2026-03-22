"use client";

import dynamic from "next/dynamic";

const ImageTo3DDemo = dynamic(
  () => import("@/components/image-to-3d-demo").then(m => ({ default: m.ImageTo3DDemo })),
  { ssr: false, loading: () => <div className="h-[400px] bg-slate-900/50 rounded-xl flex items-center justify-center"><div className="text-slate-400 animate-pulse">Loading 3D Demo...</div></div> }
);

// Photo-to-3D construction model demo
export default function Demo3DPage() {
  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="bg-slate-900/80 border-b border-white/5 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src="/logo.jpg" alt="BuildBid" className="w-10 h-10 rounded-lg" />
            <div>
              <span className="text-xl font-bold text-white tracking-tight">BuildBid</span>
              <span className="text-xs text-slate-500 ml-2 hidden sm:inline">3D Model Generator</span>
            </div>
          </div>
          <a href="https://buildbid.app" className="px-4 py-2 text-sm text-slate-400 hover:text-white transition-colors">
            ← Back to App
          </a>
        </div>
      </header>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">Photo → 3D Model Demo</h1>
          <p className="text-slate-400 max-w-2xl">
            Upload any construction site photo and we&apos;ll generate an interactive 3D model in seconds.
            The system automatically calculates volumes and estimates material costs for concrete, rebar, and formwork.
          </p>
        </div>

        <ImageTo3DDemo />

        {/* How it works */}
        <div className="mt-12 bg-slate-900/50 border border-white/5 rounded-xl p-6">
          <h3 className="text-lg font-bold text-white mb-4">How It Works</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
            <div className="text-center">
              <div className="text-3xl mb-2">📸</div>
              <p className="text-sm font-semibold text-white mb-1">1. Upload Photo</p>
              <p className="text-xs text-slate-400">Take a photo of any construction element — foundation, wall, column, slab, or full structure</p>
            </div>
            <div className="text-center">
              <div className="text-3xl mb-2">🧊</div>
              <p className="text-sm font-semibold text-white mb-1">2. AI Generates 3D</p>
              <p className="text-xs text-slate-400">Tripo3D v2.5 reconstructs a full 3D mesh from the single image in ~30 seconds</p>
            </div>
            <div className="text-center">
              <div className="text-3xl mb-2">📐</div>
              <p className="text-sm font-semibold text-white mb-1">3. Auto-Calculate</p>
              <p className="text-xs text-slate-400">Volume, concrete CY, rebar weight, and formwork area computed automatically with cost estimates</p>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-white/5 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <img src="/logo.jpg" alt="BuildBid" className="w-8 h-8 rounded" />
            <span className="text-sm font-bold text-white">BuildBid</span>
          </div>
          <p className="text-xs text-slate-500 text-center">Powered by Tripo3D v2.5 · Three.js · AI Volume Estimation</p>
          <a href="https://buildbid.app" className="px-4 py-2 bg-blue-600 text-white text-sm font-semibold rounded-lg hover:bg-blue-700 transition-colors">
            Get Your Estimate →
          </a>
        </div>
      </footer>
    </div>
  );
}
