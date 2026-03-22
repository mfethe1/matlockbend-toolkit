"use client";

import { useState, lazy, Suspense } from "react";

const FloorPlan3D = lazy(() => import("@/components/FloorPlan3D"));

interface LineItem {
  id: string;
  category: string;
  description: string;
  quantity: number;
  unit: string;
  unitCost: number;
  totalCost: number;
  confidence: number;
}

const demoLineItems: LineItem[] = [
  // Mainline Pipe
  { id: "1", category: "Mainline Pipe", description: '8" DIP Sanitary Sewer (0-6\' depth)', quantity: 1420, unit: "LF", unitCost: 62.00, totalCost: 88040, confidence: 0.95 },
  { id: "2", category: "Mainline Pipe", description: '8" DIP Sanitary Sewer (6-8\' depth)', quantity: 1380, unit: "LF", unitCost: 72.00, totalCost: 99360, confidence: 0.93 },
  { id: "3", category: "Mainline Pipe", description: '8" DIP Sanitary Sewer (8-10\' depth)', quantity: 848, unit: "LF", unitCost: 85.00, totalCost: 72080, confidence: 0.91 },
  { id: "4", category: "Mainline Pipe", description: '8" DIP Sanitary Sewer (10-12\' depth)', quantity: 300, unit: "LF", unitCost: 98.00, totalCost: 29400, confidence: 0.88 },
  { id: "5", category: "Mainline Pipe", description: '8" PVC SDR-26 Sanitary Sewer (0-6\' depth)', quantity: 1650, unit: "LF", unitCost: 48.00, totalCost: 79200, confidence: 0.94 },
  { id: "6", category: "Mainline Pipe", description: '8" PVC SDR-26 Sanitary Sewer (6-8\' depth)', quantity: 1328, unit: "LF", unitCost: 56.00, totalCost: 74368, confidence: 0.92 },
  { id: "7", category: "Mainline Pipe", description: '8" PVC SDR-26 Sanitary Sewer (8-10\' depth)', quantity: 900, unit: "LF", unitCost: 68.00, totalCost: 61200, confidence: 0.90 },

  // Laterals & Service
  { id: "8", category: "Laterals & Service", description: '6" PVC SDR-26 Service Laterals', quantity: 3200, unit: "LF", unitCost: 38.00, totalCost: 121600, confidence: 0.94 },
  { id: "9", category: "Laterals & Service", description: "4\" PVC Cleanouts w/ Cast Iron Cover", quantity: 80, unit: "EA", unitCost: 285.00, totalCost: 22800, confidence: 0.96 },
  { id: "10", category: "Laterals & Service", description: '8"x6" PVC Tee Wye Fittings', quantity: 71, unit: "EA", unitCost: 165.00, totalCost: 11715, confidence: 0.95 },
  { id: "11", category: "Laterals & Service", description: '6" PVC 45° Bends', quantity: 71, unit: "EA", unitCost: 78.00, totalCost: 5538, confidence: 0.95 },

  // Manholes
  { id: "12", category: "Manholes", description: '48" Precast Concrete Manhole (per VF)', quantity: 478, unit: "VF", unitCost: 310.00, totalCost: 148180, confidence: 0.93 },
  { id: "13", category: "Manholes", description: '48" Precast Manhole Base Section', quantity: 53, unit: "EA", unitCost: 1850.00, totalCost: 98050, confidence: 0.92 },
  { id: "14", category: "Manholes", description: "Manhole Frame & Cover (traffic rated)", quantity: 53, unit: "EA", unitCost: 625.00, totalCost: 33125, confidence: 0.96 },
  { id: "15", category: "Manholes", description: "Manhole Drop Connection Assembly", quantity: 8, unit: "EA", unitCost: 2200.00, totalCost: 17600, confidence: 0.85 },

  // Bedding & Backfill
  { id: "16", category: "Bedding & Backfill", description: "ODOT #304 Pipe Bedding Material", quantity: 3940, unit: "TN", unitCost: 28.50, totalCost: 112290, confidence: 0.94 },
  { id: "17", category: "Bedding & Backfill", description: "Select Granular Backfill", quantity: 5200, unit: "TN", unitCost: 18.00, totalCost: 93600, confidence: 0.88 },
  { id: "18", category: "Bedding & Backfill", description: "Trench Compaction (95% Proctor)", quantity: 7826, unit: "LF", unitCost: 4.50, totalCost: 35217, confidence: 0.92 },

  // Jack & Bore
  { id: "19", category: "Jack & Bore / Crossings", description: '24" Steel Casing Jack & Bore', quantity: 180, unit: "LF", unitCost: 385.00, totalCost: 69300, confidence: 0.87 },
  { id: "20", category: "Jack & Bore / Crossings", description: "Bore Pit Excavation & Restoration", quantity: 4, unit: "EA", unitCost: 4500.00, totalCost: 18000, confidence: 0.85 },

  // Outfall
  { id: "21", category: "Outfall Sewer", description: '8" PVC Outfall Sewer Main', quantity: 4852, unit: "LF", unitCost: 54.00, totalCost: 262008, confidence: 0.91 },
  { id: "22", category: "Outfall Sewer", description: "Outfall Manholes (48\" precast)", quantity: 18, unit: "EA", unitCost: 6800.00, totalCost: 122400, confidence: 0.89 },
  { id: "23", category: "Outfall Sewer", description: "Outfall Creek Crossing / Headwall", quantity: 1, unit: "LS", unitCost: 28500.00, totalCost: 28500, confidence: 0.82 },

  // Site Work
  { id: "24", category: "Site Work & Restoration", description: "Erosion & Sediment Control", quantity: 1, unit: "LS", unitCost: 32000.00, totalCost: 32000, confidence: 0.90 },
  { id: "25", category: "Site Work & Restoration", description: "Pavement Repair & Restoration", quantity: 2800, unit: "SF", unitCost: 12.50, totalCost: 35000, confidence: 0.88 },
  { id: "26", category: "Site Work & Restoration", description: "Seeding & Mulching Restoration", quantity: 4.2, unit: "AC", unitCost: 3800.00, totalCost: 15960, confidence: 0.92 },
  { id: "27", category: "Site Work & Restoration", description: "Dewatering (Allowance)", quantity: 1, unit: "LS", unitCost: 45000.00, totalCost: 45000, confidence: 0.78 },
  { id: "28", category: "Site Work & Restoration", description: "Traffic Control & MOT", quantity: 1, unit: "LS", unitCost: 18000.00, totalCost: 18000, confidence: 0.90 },

  // Testing & Inspection
  { id: "29", category: "Testing & QC", description: "Air Testing / Mandrel Testing", quantity: 7826, unit: "LF", unitCost: 2.25, totalCost: 17609, confidence: 0.94 },
  { id: "30", category: "Testing & QC", description: "CCTV Inspection", quantity: 7826, unit: "LF", unitCost: 1.75, totalCost: 13696, confidence: 0.95 },
  { id: "31", category: "Testing & QC", description: "Vacuum Testing (Manholes)", quantity: 71, unit: "EA", unitCost: 185.00, totalCost: 13135, confidence: 0.93 },

  // Mobilization
  { id: "32", category: "General Conditions", description: "Mobilization / Demobilization", quantity: 1, unit: "LS", unitCost: 65000.00, totalCost: 65000, confidence: 0.95 },
  { id: "33", category: "General Conditions", description: "Construction Layout & Staking", quantity: 1, unit: "LS", unitCost: 22000.00, totalCost: 22000, confidence: 0.92 },
  { id: "34", category: "General Conditions", description: "As-Built Survey & Documentation", quantity: 1, unit: "LS", unitCost: 15000.00, totalCost: 15000, confidence: 0.94 },
  { id: "35", category: "General Conditions", description: "Bonds & Insurance", quantity: 1, unit: "LS", unitCost: 38000.00, totalCost: 38000, confidence: 0.96 },
];

const subtotal = demoLineItems.reduce((s, i) => s + i.totalCost, 0);
const overhead = Math.round(subtotal * 0.08);
const profit = Math.round(subtotal * 0.10);
const contingency = Math.round(subtotal * 0.05);
const total = subtotal + overhead + profit + contingency;

// Group items
const grouped = demoLineItems.reduce((acc, item) => {
  if (!acc[item.category]) acc[item.category] = [];
  acc[item.category].push(item);
  return acc;
}, {} as Record<string, LineItem[]>);

const categoryColors: Record<string, string> = {
  "Mainline Pipe": "bg-blue-500",
  "Laterals & Service": "bg-emerald-500",
  "Manholes": "bg-amber-500",
  "Bedding & Backfill": "bg-orange-500",
  "Jack & Bore / Crossings": "bg-red-500",
  "Outfall Sewer": "bg-purple-500",
  "Site Work & Restoration": "bg-teal-500",
  "Testing & QC": "bg-indigo-500",
  "General Conditions": "bg-gray-500",
};

// Demo room data for the 3D floor plan viewer
const demoRooms = [
  { id: "r1", name: "Main Office", area: 1200, perimeter: 140, doors: 2, windows: 4 },
  { id: "r2", name: "Equipment Storage", area: 800, perimeter: 116, doors: 2, windows: 1 },
  { id: "r3", name: "Break Room", area: 400, perimeter: 80, doors: 1, windows: 2 },
  { id: "r4", name: "Conference Room", area: 350, perimeter: 76, doors: 1, windows: 3 },
  { id: "r5", name: "Pump Station A", area: 600, perimeter: 100, doors: 2, windows: 0 },
  { id: "r6", name: "Pump Station B", area: 600, perimeter: 100, doors: 2, windows: 0 },
  { id: "r7", name: "Lab / Testing", area: 300, perimeter: 70, doors: 1, windows: 1 },
  { id: "r8", name: "Bathroom", area: 120, perimeter: 44, doors: 1, windows: 1 },
  { id: "r9", name: "Entry / Lobby", area: 200, perimeter: 58, doors: 2, windows: 2 },
  { id: "r10", name: "Garage / Vehicle Bay", area: 960, perimeter: 128, doors: 3, windows: 0 },
];

export default function DemoPage() {
  const [activeTab, setActiveTab] = useState<"summary" | "detail" | "breakdown">("summary");
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set());

  const toggleCategory = (cat: string) => {
    setExpandedCategories(prev => {
      const next = new Set(prev);
      next.has(cat) ? next.delete(cat) : next.add(cat);
      return next;
    });
  };

  const formatCurrency = (n: number) => "$" + n.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 0 });
  const formatDate = () => {
    return new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });
  };

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Top Bar */}
      <div className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-3 flex justify-between items-center">
          <div className="flex items-center gap-3">
            <a href="/" className="text-2xl font-bold tracking-tight">
              Build<span className="text-blue-600">Bid</span>
            </a>
            <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full font-medium">
              DEMO
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden sm:inline text-sm text-slate-500">{formatDate()}</span>
            <a
              href="/upload"
              className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg font-medium hover:bg-blue-700 transition shadow-sm"
            >
              Try With Your Plans →
            </a>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8 space-y-8">
        {/* Project Header */}
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 md:p-8">
          <div className="flex flex-col md:flex-row md:justify-between md:items-start gap-4">
            <div className="space-y-1">
              <p className="text-sm font-medium text-blue-600 uppercase tracking-wide">Construction Estimate</p>
              <h1 className="text-3xl md:text-4xl font-bold text-slate-900">Creek Park Subdivision</h1>
              <p className="text-lg text-slate-600">Sanitary Sewer Infrastructure · ~80 Lots</p>
              <div className="flex flex-wrap gap-3 mt-3">
                <span className="inline-flex items-center gap-1.5 text-sm text-slate-600 bg-slate-100 px-3 py-1 rounded-full">
                  📐 7,826 LF Mainline
                </span>
                <span className="inline-flex items-center gap-1.5 text-sm text-slate-600 bg-slate-100 px-3 py-1 rounded-full">
                  🔵 53 Manholes
                </span>
                <span className="inline-flex items-center gap-1.5 text-sm text-slate-600 bg-slate-100 px-3 py-1 rounded-full">
                  🏠 80 Service Laterals
                </span>
                <span className="inline-flex items-center gap-1.5 text-sm text-slate-600 bg-slate-100 px-3 py-1 rounded-full">
                  🚇 4,852 LF Outfall
                </span>
              </div>
            </div>
            <div className="text-right bg-gradient-to-br from-green-50 to-emerald-50 border border-green-200 rounded-xl p-5 min-w-[200px]">
              <p className="text-sm text-green-700 font-medium">Total Estimate</p>
              <p className="text-4xl font-bold text-green-800 tracking-tight">{formatCurrency(total)}</p>
              <p className="text-xs text-green-600 mt-1">Incl. OH&P + 5% Contingency</p>
            </div>
          </div>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {[
            { label: "Direct Cost", value: formatCurrency(subtotal), icon: "💰" },
            { label: "Overhead (8%)", value: formatCurrency(overhead), icon: "🏗️" },
            { label: "Profit (10%)", value: formatCurrency(profit), icon: "📈" },
            { label: "Contingency (5%)", value: formatCurrency(contingency), icon: "🛡️" },
            { label: "Cost / Lot", value: formatCurrency(Math.round(total / 80)), icon: "🏠" },
          ].map((stat) => (
            <div key={stat.label} className="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
              <div className="flex items-center gap-2">
                <span className="text-lg">{stat.icon}</span>
                <p className="text-xs text-slate-500 uppercase tracking-wide">{stat.label}</p>
              </div>
              <p className="text-xl font-bold text-slate-900 mt-1">{stat.value}</p>
            </div>
          ))}
        </div>

        {/* 3D Floor Plan */}
        <Suspense
          fallback={
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-8 text-center">
              <div className="inline-block h-10 w-10 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent" />
              <p className="mt-3 text-sm text-slate-500">Loading 3D view...</p>
            </div>
          }
        >
          <FloorPlan3D rooms={demoRooms} />
        </Suspense>

        {/* Tabs */}
        <div className="flex gap-1 bg-white rounded-xl p-1.5 shadow-sm border border-slate-200">
          {(["summary", "detail", "breakdown"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`flex-1 py-2.5 px-4 rounded-lg text-sm font-medium transition ${
                activeTab === tab
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
              }`}
            >
              {tab === "summary" ? "📋 Summary" : tab === "detail" ? "📊 Line Items" : "🍩 Breakdown"}
            </button>
          ))}
        </div>

        {/* Summary Tab */}
        {activeTab === "summary" && (
          <div className="space-y-4">
            {Object.entries(grouped).map(([category, items]) => {
              const catTotal = items.reduce((s, i) => s + i.totalCost, 0);
              const pct = ((catTotal / subtotal) * 100).toFixed(1);
              const isExpanded = expandedCategories.has(category);
              return (
                <div key={category} className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
                  <button
                    onClick={() => toggleCategory(category)}
                    className="w-full flex items-center justify-between p-4 hover:bg-slate-50 transition"
                  >
                    <div className="flex items-center gap-3">
                      <div className={`w-3 h-3 rounded-full ${categoryColors[category] || "bg-gray-400"}`} />
                      <span className="font-semibold text-slate-900">{category}</span>
                      <span className="text-xs text-slate-400">{items.length} items</span>
                    </div>
                    <div className="flex items-center gap-4">
                      <span className="text-xs text-slate-400">{pct}%</span>
                      <span className="font-bold text-slate-900">{formatCurrency(catTotal)}</span>
                      <span className="text-slate-400 text-sm">{isExpanded ? "▲" : "▼"}</span>
                    </div>
                  </button>
                  {isExpanded && (
                    <div className="border-t border-slate-100 px-4 pb-3">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="text-xs text-slate-400 uppercase tracking-wider">
                            <th className="text-left py-2 font-medium">Description</th>
                            <th className="text-right py-2 font-medium">Qty</th>
                            <th className="text-right py-2 font-medium">Unit</th>
                            <th className="text-right py-2 font-medium">Unit Cost</th>
                            <th className="text-right py-2 font-medium">Total</th>
                            <th className="text-right py-2 font-medium w-16">Conf.</th>
                          </tr>
                        </thead>
                        <tbody>
                          {items.map((item) => (
                            <tr key={item.id} className="border-t border-slate-50">
                              <td className="py-2 text-slate-700">{item.description}</td>
                              <td className="py-2 text-right text-slate-600">{item.quantity.toLocaleString()}</td>
                              <td className="py-2 text-right text-slate-400">{item.unit}</td>
                              <td className="py-2 text-right text-slate-600">${item.unitCost.toFixed(2)}</td>
                              <td className="py-2 text-right font-medium text-slate-900">{formatCurrency(item.totalCost)}</td>
                              <td className="py-2 text-right">
                                <span className={`text-xs px-1.5 py-0.5 rounded ${
                                  item.confidence >= 0.9 ? "bg-green-100 text-green-700" :
                                  item.confidence >= 0.8 ? "bg-yellow-100 text-yellow-700" :
                                  "bg-orange-100 text-orange-700"
                                }`}>
                                  {Math.round(item.confidence * 100)}%
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              );
            })}

            {/* Totals */}
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-5 space-y-2">
              <div className="flex justify-between text-slate-700">
                <span>Direct Cost Subtotal</span>
                <span className="font-medium">{formatCurrency(subtotal)}</span>
              </div>
              <div className="flex justify-between text-slate-500">
                <span>General Overhead (8%)</span>
                <span>{formatCurrency(overhead)}</span>
              </div>
              <div className="flex justify-between text-slate-500">
                <span>Profit (10%)</span>
                <span>{formatCurrency(profit)}</span>
              </div>
              <div className="flex justify-between text-slate-500">
                <span>Contingency (5%)</span>
                <span>{formatCurrency(contingency)}</span>
              </div>
              <div className="border-t border-slate-200 pt-3 flex justify-between text-xl font-bold text-green-700">
                <span>Total Estimate</span>
                <span>{formatCurrency(total)}</span>
              </div>
            </div>
          </div>
        )}

        {/* Detail Tab */}
        {activeTab === "detail" && (
          <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 border-b border-slate-200">
                  <tr className="text-xs text-slate-500 uppercase tracking-wider">
                    <th className="text-left p-3 font-medium">#</th>
                    <th className="text-left p-3 font-medium">Category</th>
                    <th className="text-left p-3 font-medium">Description</th>
                    <th className="text-right p-3 font-medium">Quantity</th>
                    <th className="text-right p-3 font-medium">Unit</th>
                    <th className="text-right p-3 font-medium">Unit Cost</th>
                    <th className="text-right p-3 font-medium">Total</th>
                  </tr>
                </thead>
                <tbody>
                  {demoLineItems.map((item, i) => (
                    <tr key={item.id} className="border-t border-slate-100 hover:bg-slate-50">
                      <td className="p-3 text-slate-400">{i + 1}</td>
                      <td className="p-3">
                        <span className="inline-flex items-center gap-1.5">
                          <span className={`w-2 h-2 rounded-full ${categoryColors[item.category] || "bg-gray-400"}`} />
                          <span className="text-slate-600 text-xs">{item.category}</span>
                        </span>
                      </td>
                      <td className="p-3 text-slate-800 font-medium">{item.description}</td>
                      <td className="p-3 text-right text-slate-700">{item.quantity.toLocaleString()}</td>
                      <td className="p-3 text-right text-slate-400">{item.unit}</td>
                      <td className="p-3 text-right text-slate-700">${item.unitCost.toFixed(2)}</td>
                      <td className="p-3 text-right font-semibold text-slate-900">{formatCurrency(item.totalCost)}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="bg-slate-50 border-t-2 border-slate-200">
                  <tr>
                    <td colSpan={6} className="p-3 text-right font-bold text-slate-700">Direct Cost Total</td>
                    <td className="p-3 text-right font-bold text-slate-900 text-lg">{formatCurrency(subtotal)}</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        )}

        {/* Breakdown Tab */}
        {activeTab === "breakdown" && (
          <div className="grid md:grid-cols-2 gap-6">
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
              <h3 className="text-lg font-semibold text-slate-900 mb-4">Cost by Category</h3>
              <div className="space-y-3">
                {Object.entries(grouped)
                  .map(([cat, items]) => ({
                    cat,
                    total: items.reduce((s, i) => s + i.totalCost, 0),
                  }))
                  .sort((a, b) => b.total - a.total)
                  .map(({ cat, total: catTotal }) => {
                    const pct = (catTotal / subtotal) * 100;
                    return (
                      <div key={cat} className="space-y-1">
                        <div className="flex justify-between text-sm">
                          <span className="text-slate-700">{cat}</span>
                          <span className="font-medium text-slate-900">{formatCurrency(catTotal)}</span>
                        </div>
                        <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${categoryColors[cat] || "bg-gray-400"}`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <p className="text-xs text-slate-400 text-right">{pct.toFixed(1)}%</p>
                      </div>
                    );
                  })}
              </div>
            </div>

            <div className="space-y-6">
              <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
                <h3 className="text-lg font-semibold text-slate-900 mb-4">Project Metrics</h3>
                <div className="grid grid-cols-2 gap-4">
                  {[
                    { label: "Total Mainline", value: "7,826 LF" },
                    { label: "Total Outfall", value: "4,852 LF" },
                    { label: "Service Laterals", value: "3,200 LF" },
                    { label: "Manholes", value: "53 EA" },
                    { label: "Jack & Bore", value: "180 LF" },
                    { label: "Lots Served", value: "~80" },
                    { label: "Avg. Confidence", value: `${Math.round(demoLineItems.reduce((s, i) => s + i.confidence, 0) / demoLineItems.length * 100)}%` },
                    { label: "Line Items", value: demoLineItems.length.toString() },
                  ].map((m) => (
                    <div key={m.label} className="border border-slate-100 rounded-lg p-3">
                      <p className="text-xs text-slate-400 uppercase tracking-wide">{m.label}</p>
                      <p className="text-lg font-bold text-slate-800">{m.value}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl p-6 text-white">
                <h3 className="text-lg font-semibold mb-2">How BuildBid Works</h3>
                <ol className="space-y-2 text-sm text-blue-100">
                  <li className="flex gap-2"><span className="font-bold text-white">1.</span> Upload your construction plans (PDF)</li>
                  <li className="flex gap-2"><span className="font-bold text-white">2.</span> AI extracts quantities & specifications</li>
                  <li className="flex gap-2"><span className="font-bold text-white">3.</span> Auto-generates pricing from cost database</li>
                  <li className="flex gap-2"><span className="font-bold text-white">4.</span> Review, adjust, and export your bid</li>
                </ol>
                <a
                  href="/upload"
                  className="mt-4 inline-block px-5 py-2.5 bg-white text-blue-700 rounded-lg font-semibold text-sm hover:bg-blue-50 transition"
                >
                  Try It Now →
                </a>
              </div>
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="flex flex-col sm:flex-row gap-3 justify-between items-center pt-4 pb-8">
          <p className="text-sm text-slate-400">
            Generated by BuildBid · AI-Powered Construction Estimating
          </p>
          <div className="flex gap-3">
            <button className="px-4 py-2 bg-white border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition shadow-sm">
              📄 Export PDF
            </button>
            <button className="px-4 py-2 bg-white border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition shadow-sm">
              📊 Export CSV
            </button>
            <button className="px-4 py-2 bg-white border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition shadow-sm">
              🔗 Share Link
            </button>
          </div>
        </div>
      </div>
    </main>
  );
}
