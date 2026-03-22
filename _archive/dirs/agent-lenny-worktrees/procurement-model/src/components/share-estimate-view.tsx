"use client";

import { useState, useMemo } from "react";
import type { LineItem, NICExclusion } from "@/types/estimate";
import dynamic from "next/dynamic";

// Lazy-load 3D viewer to avoid SSR issues
const BOM3DViewer = dynamic(() => import("@/components/bom-3d-viewer").then(m => ({ default: m.BOM3DViewer })), {
  ssr: false,
  loading: () => (
    <div className="h-[500px] bg-slate-900/50 rounded-xl flex items-center justify-center">
      <div className="text-slate-400 animate-pulse">Loading 3D Viewer...</div>
    </div>
  ),
});

interface ShareEstimateProps {
  estimate: {
    id: string;
    projectName: string;
    createdAt: string;
    status: string;
    lineItems: LineItem[];
    rooms: { id: string; name: string; area: number; perimeter: number; doors: number; windows: number }[];
    subtotal: number;
    markup: number;
    total: number;
    totalCost?: number;
    confidence: number;
    lowRange: number;
    highRange: number;
    nicExclusions: NICExclusion[];
    blueprintUrl: string;
  };
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

function generateCSV(estimate: ShareEstimateProps["estimate"]) {
  const headers = ["Category", "Description", "Quantity", "Unit", "Unit Cost", "Total Cost", "Needs Review"];
  const rows = estimate.lineItems.map(item => [
    `"${item.category || 'Uncategorized'}"`,
    `"${item.description.replace(/"/g, '""')}"`,
    item.quantity,
    `"${item.unit}"`,
    item.unitCost,
    item.totalCost || 0,
    item.needsReview ? "Yes" : "No"
  ]);

  const csvContent = [
    headers.join(","),
    ...rows.map(row => row.join(","))
  ].join("\n");

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.setAttribute("href", url);
  link.setAttribute("download", `Estimate-${estimate.projectName.replace(/[^a-z0-9]/gi, '_')}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

function generateEmailDraft(estimate: ShareEstimateProps["estimate"], provider: "gmail" | "outlook" | "mailto") {
  const totalAmount = estimate.total || estimate.totalCost || estimate.subtotal || 0;
  const subject = encodeURIComponent(`Estimate for ${estimate.projectName}`);
  
  let bodyText = `Hi there,\n\nHere is the estimate for ${estimate.projectName}.\n\n`;
  bodyText += `Total Estimate: ${formatCurrency(totalAmount)}\n`;
  if (estimate.lowRange > 0 && estimate.highRange > 0) {
    bodyText += `Confidence Range: ${formatCurrency(estimate.lowRange)} - ${formatCurrency(estimate.highRange)}\n`;
  }
  bodyText += `\nLine items: ${estimate.lineItems.length}\n`;
  
  // You could also link back to the shared view if there's a URL
  bodyText += `\nPlease let us know if you have any questions.\n\nThank you!`;
  
  const body = encodeURIComponent(bodyText);

  let url = "";
  if (provider === "gmail") {
    url = `https://mail.google.com/mail/?view=cm&fs=1&su=${subject}&body=${body}`;
  } else if (provider === "outlook") {
    url = `https://outlook.office.com/mail/deeplink/compose?subject=${subject}&body=${body}`;
  } else {
    url = `mailto:?subject=${subject}&body=${body}`;
  }

  window.open(url, "_blank");
}

function confidenceBadge(confidence: number) {
  const pct = Math.round(confidence * 100);
  const color =
    pct >= 85 ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/30" :
    pct >= 70 ? "bg-amber-500/20 text-amber-400 border-amber-500/30" :
    "bg-red-500/20 text-red-400 border-red-500/30";
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium border ${color}`}>
      {pct}% confidence
    </span>
  );
}

export function ShareEstimateView({ estimate }: ShareEstimateProps) {
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set());
  const [activeTab, setActiveTab] = useState<"details" | "3d">("details");

  // Group line items by category
  const grouped = useMemo(() => {
    const map = new Map<string, { items: LineItem[]; subtotal: number }>();
    for (const item of estimate.lineItems) {
      const cat = item.category || "Uncategorized";
      if (!map.has(cat)) map.set(cat, { items: [], subtotal: 0 });
      const group = map.get(cat)!;
      group.items.push(item);
      group.subtotal += item.totalCost || 0;
    }
    // Sort by subtotal descending
    return Array.from(map.entries()).sort((a, b) => b[1].subtotal - a[1].subtotal);
  }, [estimate.lineItems]);

  const toggleCategory = (cat: string) => {
    setExpandedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(cat)) next.delete(cat);
      else next.add(cat);
      return next;
    });
  };

  const expandAll = () => setExpandedCategories(new Set(grouped.map(([cat]) => cat)));
  const collapseAll = () => setExpandedCategories(new Set());

  const totalAmount = estimate.total || estimate.totalCost || estimate.subtotal || 0;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur-sm sticky top-0 z-50 print:static print:border-slate-300">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img
              src="/buildbid-logo.jpg"
              alt="BuildBid"
              className="w-10 h-10 rounded-lg object-cover ring-1 ring-blue-500/40"
            />
            <div>
              <h1 className="text-xl font-bold text-white">BuildBid</h1>
              <p className="text-xs text-slate-400">AI-Powered Construction Estimation</p>
            </div>
          </div>
          <div className="hidden sm:flex items-center gap-4 text-sm text-slate-400">
            <span>Estimate #{estimate.id.slice(0, 8)}</span>
            <span>•</span>
            <span>{formatDate(estimate.createdAt)}</span>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Project Header */}
        <section className="bg-gradient-to-r from-blue-600/20 to-slate-900/50 rounded-2xl p-6 sm:p-8 border border-blue-500/20">
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
            <div>
              <h2 className="text-2xl sm:text-3xl font-bold text-white mb-2">
                {estimate.projectName}
              </h2>
              <div className="flex flex-wrap items-center gap-3 text-sm">
                <span className={`px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wide ${
                  estimate.status === "finalized"
                    ? "bg-emerald-500/20 text-emerald-400"
                    : estimate.status === "review"
                    ? "bg-amber-500/20 text-amber-400"
                    : "bg-blue-500/20 text-blue-400"
                }`}>
                  {estimate.status}
                </span>
                {confidenceBadge(estimate.confidence)}
                <span className="text-slate-400">{estimate.lineItems.length} line items</span>
                {estimate.rooms.length > 0 && (
                  <span className="text-slate-400">{estimate.rooms.length} rooms/zones</span>
                )}
              </div>
            </div>
            <div className="flex flex-col items-end gap-3 text-right">
              <div>
                <p className="text-sm text-slate-400">Estimated Total</p>
                <p className="text-3xl sm:text-4xl font-bold text-white">
                  {formatCurrency(totalAmount)}
                </p>
                {estimate.lowRange > 0 && estimate.highRange > 0 && (
                  <p className="text-sm text-slate-400 mt-1">
                    Range: {formatCurrency(estimate.lowRange)} — {formatCurrency(estimate.highRange)}
                  </p>
                )}
              </div>
              
              <div className="flex flex-wrap items-center gap-2 print:hidden">
                <button
                  onClick={() => window.print()}
                  className="px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-md border border-slate-700 transition-colors flex items-center gap-1.5"
                >
                  📄 PDF
                </button>
                <button
                  onClick={() => generateCSV(estimate)}
                  className="px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-md border border-slate-700 transition-colors flex items-center gap-1.5"
                >
                  📊 CSV
                </button>
                <div className="h-4 w-px bg-slate-700 mx-1"></div>
                <button
                  onClick={() => generateEmailDraft(estimate, "gmail")}
                  className="px-3 py-1.5 text-xs font-medium bg-red-500/10 hover:bg-red-500/20 text-red-400 rounded-md border border-red-500/20 transition-colors flex items-center gap-1.5"
                >
                  📧 Gmail
                </button>
                <button
                  onClick={() => generateEmailDraft(estimate, "outlook")}
                  className="px-3 py-1.5 text-xs font-medium bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 rounded-md border border-blue-500/20 transition-colors flex items-center gap-1.5"
                >
                  📧 Outlook
                </button>
              </div>
            </div>
          </div>
        </section>

        {/* Tab Navigation */}
        <div className="flex gap-2 border-b border-slate-800 print:hidden">
          <button
            onClick={() => setActiveTab("details")}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === "details"
                ? "border-blue-500 text-blue-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            📋 Estimate Details
          </button>
          <button
            onClick={() => setActiveTab("3d")}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === "3d"
                ? "border-blue-500 text-blue-400"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            🧊 3D Visualization
          </button>
        </div>

        {/* Details Tab */}
        {activeTab === "details" && (
          <>
            {/* Summary Cards */}
            <section className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-800">
                <p className="text-xs text-slate-400 uppercase tracking-wide">Subtotal</p>
                <p className="text-lg font-bold text-white mt-1">{formatCurrency(estimate.subtotal)}</p>
              </div>
              <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-800">
                <p className="text-xs text-slate-400 uppercase tracking-wide">Markup</p>
                <p className="text-lg font-bold text-white mt-1">{estimate.markup}%</p>
              </div>
              <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-800">
                <p className="text-xs text-slate-400 uppercase tracking-wide">Categories</p>
                <p className="text-lg font-bold text-white mt-1">{grouped.length}</p>
              </div>
              <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-800">
                <p className="text-xs text-slate-400 uppercase tracking-wide">Confidence</p>
                <p className="text-lg font-bold text-white mt-1">{Math.round(estimate.confidence * 100)}%</p>
              </div>
            </section>

            {/* Line Items by Category */}
            <section>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white">Line Items by Category</h3>
                <div className="flex gap-2 print:hidden">
                  <button onClick={expandAll} className="text-xs text-blue-400 hover:text-blue-300">
                    Expand All
                  </button>
                  <span className="text-slate-600">|</span>
                  <button onClick={collapseAll} className="text-xs text-blue-400 hover:text-blue-300">
                    Collapse All
                  </button>
                </div>
              </div>

              <div className="space-y-2">
                {grouped.map(([category, { items, subtotal }]) => {
                  const isExpanded = expandedCategories.has(category);
                  return (
                    <div
                      key={category}
                      className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden"
                    >
                      {/* Category Header */}
                      <button
                        onClick={() => toggleCategory(category)}
                        className="w-full flex items-center justify-between px-4 sm:px-6 py-4 hover:bg-slate-800/50 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <span
                            className={`text-xs transition-transform ${isExpanded ? "rotate-90" : ""}`}
                          >
                            ▶
                          </span>
                          <span className="font-semibold text-white">{category}</span>
                          <span className="text-xs text-slate-400">({items.length} items)</span>
                        </div>
                        <span className="font-semibold text-blue-400">
                          {formatCurrency(subtotal)}
                        </span>
                      </button>

                      {/* Expanded Items */}
                      {isExpanded && (
                        <div className="border-t border-slate-800">
                          <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                              <thead>
                                <tr className="text-xs text-slate-400 uppercase tracking-wide">
                                  <th className="text-left px-4 sm:px-6 py-2">Description</th>
                                  <th className="text-right px-3 py-2">Qty</th>
                                  <th className="text-center px-3 py-2">Unit</th>
                                  <th className="text-right px-3 py-2">Unit Cost</th>
                                  <th className="text-right px-4 sm:px-6 py-2">Total</th>
                                </tr>
                              </thead>
                              <tbody>
                                {items.map((item, idx) => (
                                  <tr
                                    key={item.id || idx}
                                    className="border-t border-slate-800/50 hover:bg-slate-800/30"
                                  >
                                    <td className="px-4 sm:px-6 py-2.5 text-slate-200">
                                      {item.description}
                                      {item.needsReview && (
                                        <span className="ml-2 text-xs text-amber-400">⚠️ Review</span>
                                      )}
                                    </td>
                                    <td className="text-right px-3 py-2.5 text-slate-300 tabular-nums">
                                      {item.quantity.toLocaleString()}
                                    </td>
                                    <td className="text-center px-3 py-2.5 text-slate-400">
                                      {item.unit}
                                    </td>
                                    <td className="text-right px-3 py-2.5 text-slate-300 tabular-nums">
                                      {formatCurrency(item.unitCost)}
                                    </td>
                                    <td className="text-right px-4 sm:px-6 py-2.5 font-medium text-white tabular-nums">
                                      {formatCurrency(item.totalCost)}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </section>

            {/* NIC Exclusions */}
            {estimate.nicExclusions && estimate.nicExclusions.length > 0 && (
              <section className="bg-amber-500/10 rounded-xl p-6 border border-amber-500/20">
                <h3 className="text-lg font-semibold text-amber-400 mb-3">
                  ⚠️ Not In Contract (NIC) Exclusions
                </h3>
                <ul className="space-y-2">
                  {estimate.nicExclusions.map((exc, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-sm">
                      <span className="text-amber-400 mt-0.5">•</span>
                      <div>
                        <span className="text-slate-200 font-medium">{exc.item}</span>
                        {exc.note && (
                          <span className="text-slate-400 ml-2">— {exc.note}</span>
                        )}
                        {exc.costImpact && (
                          <span className="text-amber-400 ml-2">
                            (est. {formatCurrency(exc.costImpact)})
                          </span>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {/* Cost Summary */}
            <section className="bg-slate-900/50 rounded-xl p-6 border border-slate-800">
              <h3 className="text-lg font-semibold text-white mb-4">Cost Summary</h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Subtotal ({estimate.lineItems.length} items)</span>
                  <span className="text-slate-200 tabular-nums">{formatCurrency(estimate.subtotal)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Markup ({estimate.markup}%)</span>
                  <span className="text-slate-200 tabular-nums">
                    {formatCurrency(estimate.subtotal * (estimate.markup / 100))}
                  </span>
                </div>
                <div className="border-t border-slate-700 pt-3 flex justify-between">
                  <span className="text-lg font-semibold text-white">Estimated Total</span>
                  <span className="text-2xl font-bold text-blue-400 tabular-nums">
                    {formatCurrency(totalAmount)}
                  </span>
                </div>
                {estimate.lowRange > 0 && estimate.highRange > 0 && (
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-400">Confidence Range</span>
                    <span className="text-slate-300 tabular-nums">
                      {formatCurrency(estimate.lowRange)} — {formatCurrency(estimate.highRange)}
                    </span>
                  </div>
                )}
              </div>
            </section>
          </>
        )}

        {/* 3D Tab */}
        {activeTab === "3d" && (
          <section>
            <BOM3DViewer lineItems={estimate.lineItems} projectName={estimate.projectName} />
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 mt-16 print:mt-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <span className="text-lg">🏗️</span>
            <span className="text-sm text-slate-400">
              Powered by{" "}
              <a
                href="https://buildbid.app"
                className="text-blue-400 hover:text-blue-300 font-medium"
                target="_blank"
                rel="noopener noreferrer"
              >
                BuildBid
              </a>{" "}
              — AI-Powered Construction Estimation
            </span>
          </div>
          <p className="text-xs text-slate-500">
            This estimate is generated using AI analysis and should be verified by a licensed estimator.
          </p>
        </div>
      </footer>

      {/* Print Styles */}
      <style jsx global>{`
        @media print {
          body { background: white !important; color: black !important; }
          .bg-slate-950 { background: white !important; }
          .bg-slate-900\\/50, .bg-slate-900 { background: #f8f9fa !important; }
          .text-white, .text-slate-100, .text-slate-200, .text-slate-300 { color: #1a1a1a !important; }
          .text-slate-400 { color: #666 !important; }
          .text-blue-400 { color: #2563eb !important; }
          .border-slate-800 { border-color: #ddd !important; }
          .print\\:hidden { display: none !important; }
        }
      `}</style>
    </div>
  );
}
