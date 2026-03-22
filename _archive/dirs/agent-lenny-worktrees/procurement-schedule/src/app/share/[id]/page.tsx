"use client";

import { useEffect, useState, useMemo, useCallback } from "react";
import { useParams, useSearchParams } from "next/navigation";
import dynamic from "next/dynamic";

const BOM3DViewer = dynamic(
  () => import("@/components/bom-3d-viewer").then(m => ({ default: m.BOM3DViewer })),
  { ssr: false, loading: () => <div className="h-[500px] bg-slate-900/50 rounded-xl flex items-center justify-center"><div className="text-slate-400 animate-pulse">Loading 3D Viewer...</div></div> }
);

const Site3DViewer = dynamic(
  () => import("@/components/site-3d-viewer").then(m => ({ default: m.Site3DViewer })),
  { ssr: false, loading: () => <div className="h-[600px] bg-slate-900/50 rounded-xl flex items-center justify-center"><div className="text-slate-400 animate-pulse">Loading 3D Site Model...</div></div> }
);

interface LineItem {
  id: string;
  description: string;
  quantity: number;
  unit: string;
  unitCost: number;
  totalCost: number;
  category?: string;
  confidence?: number;
  source?: string;
}

interface MarkupConfig {
  overhead: number;    // %
  profit: number;      // %
  bond_insurance: number; // %
  contingency: number; // %
  mobilization: number; // %
  distributeEvenly: boolean; // bake into line items vs. show as separate
}

interface EstimateData {
  id: string;
  projectName: string;
  createdAt: string;
  lineItems: LineItem[];
  rooms?: any[];
  subtotal: number;
  markup: number;
  total: number;
  lowRange?: number;
  highRange?: number;
  confidence?: { overall?: number };
  markupConfig?: MarkupConfig;
}

const DEFAULT_MARKUP: MarkupConfig = {
  overhead: 10,
  profit: 10,
  bond_insurance: 2.5,
  contingency: 5,
  mobilization: 5,
  distributeEvenly: false,
};

function fmtFull(n: number): string {
  return `$${Math.round(n).toLocaleString("en-US")}`;
}

function fmtPct(n: number): string {
  return `${n.toFixed(1)}%`;
}

export default function ShareEstimatePage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const id = params.id as string;
  const [estimate, setEstimate] = useState<EstimateData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeView, setActiveView] = useState<"estimate" | "3d" | "materials">("estimate");
  
  // View mode: contractor (full internal) vs customer (clean external)
  const viewParam = searchParams.get("view");
  const [viewMode, setViewMode] = useState<"contractor" | "customer" | "subcontractor">(
    viewParam === "customer"
      ? "customer"
      : viewParam === "subcontractor"
        ? "subcontractor"
        : "contractor"
  );
  const [allowedView, setAllowedView] = useState<"contractor" | "customer" | "subcontractor">("contractor");
  
  const viewRank: Record<"contractor" | "customer" | "subcontractor", number> = {
    subcontractor: 1,
    customer: 2,
    contractor: 3,
  };
  const canUseView = useCallback((next: "contractor" | "customer" | "subcontractor") => {
    return viewRank[next] <= viewRank[allowedView];
  }, [allowedView]);

  // Markup configuration (editable in contractor mode)
  const [markupConfig, setMarkupConfig] = useState<MarkupConfig>(DEFAULT_MARKUP);
  const [showMarkupEditor, setShowMarkupEditor] = useState(false);
  const [shareToken, setShareToken] = useState<string | null>(null);
  const [isPublicShare, setIsPublicShare] = useState(false);

  const normalizeEstimate = useCallback((raw: any): EstimateData => {
    const est = raw?.estimate || raw;
    const data = est?.data || est;
    const items = data.lineItems || data.line_items || [];
    const computedSubtotal = items.reduce((s: number, i: any) => s + (i.totalCost || 0), 0);
    if (!data.subtotal || data.subtotal === 0) data.subtotal = computedSubtotal;
    if (!data.total || data.total === 0) data.total = data.subtotal;
    if (!data.lowRange) data.lowRange = Math.round(data.subtotal * 0.85);
    if (!data.highRange) data.highRange = Math.round(data.subtotal * 1.20);
    if (data.markupConfig) setMarkupConfig(data.markupConfig);
    return data as EstimateData;
  }, []);

  useEffect(() => {
    const requestedView =
      viewParam === "customer" ? "customer" : viewParam === "subcontractor" ? "subcontractor" : "contractor";

    fetch(`/api/estimate/${id}?view=${requestedView}`, {
      headers: { "x-share-token": id, "x-view-intent": requestedView },
    })
      .then((r) => r.json())
      .then((d) => {
        if (d.allowedView) {
          setAllowedView(d.allowedView);
        }
        if (d.effectiveView) {
          setViewMode(d.effectiveView);
        }

        const data = normalizeEstimate(d);
        setEstimate(data);
        setShareToken(id);
        setIsPublicShare(Boolean(d.shareTokenUsed));
        setLoading(false);
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, [id, viewParam, normalizeEstimate]);

  useEffect(() => {
    if (isPublicShare) return;

    let cancelled = false;

    async function ensureShareToken() {
      try {
        const resp = await fetch(`/api/share/${id}`, { method: "POST" });
        if (!resp.ok) return;
        const payload = await resp.json();
        if (!cancelled && typeof payload?.token === "string") {
          setShareToken(payload.token);
        }
      } catch {
        // Non-fatal: fallback to internal id link
      }
    }

    ensureShareToken();
    return () => {
      cancelled = true;
    };
  }, [id, isPublicShare]);

  // Calculated values from markup config
  const totalMarkupPct = markupConfig.overhead + markupConfig.profit + markupConfig.bond_insurance + markupConfig.contingency + markupConfig.mobilization;
  const markupMultiplier = 1 + totalMarkupPct / 100;
  
  const subtotal = estimate?.subtotal || 0;
  const totalWithMarkup = Math.round(subtotal * markupMultiplier);
  const markupDollar = totalWithMarkup - subtotal;
  const profitDollar = Math.round(subtotal * (markupConfig.profit / 100));
  const overheadDollar = Math.round(subtotal * (markupConfig.overhead / 100));
  const bondDollar = Math.round(subtotal * (markupConfig.bond_insurance / 100));
  const contingencyDollar = Math.round(subtotal * (markupConfig.contingency / 100));
  const mobilizationDollar = Math.round(subtotal * (markupConfig.mobilization / 100));

  // Line items with markup distributed
  const markedUpItems = useMemo(() => {
    if (!estimate) return [];
    return estimate.lineItems.map(item => ({
      ...item,
      markedUpUnitCost: item.unitCost * markupMultiplier,
      markedUpTotal: Math.round(item.totalCost * markupMultiplier),
      markupAmount: Math.round(item.totalCost * (totalMarkupPct / 100)),
      profitAmount: Math.round(item.totalCost * (markupConfig.profit / 100)),
    }));
  }, [estimate, markupMultiplier, totalMarkupPct, markupConfig.profit]);

  // Category breakdown
  const categories = useMemo(() => {
    if (!estimate) return {};
    return estimate.lineItems.reduce<Record<string, LineItem[]>>((acc, item) => {
      const cat = item.category || "General";
      if (!acc[cat]) acc[cat] = [];
      acc[cat].push(item);
      return acc;
    }, {});
  }, [estimate]);

  const catTotals = useMemo(() => {
    return Object.entries(categories).map(([name, items]) => ({
      name,
      baseCost: items.reduce((s, i) => s + i.totalCost, 0),
      markedUpCost: Math.round(items.reduce((s, i) => s + i.totalCost, 0) * markupMultiplier),
      count: items.length,
    })).sort((a, b) => b.baseCost - a.baseCost);
  }, [categories, markupMultiplier]);

  const maxCatTotal = Math.max(...catTotals.map(c => c.markedUpCost), 1);

  // Saving state
  const [saving, setSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<string | null>(null);

  // Update markup field
  const updateMarkup = useCallback((field: keyof MarkupConfig, value: number | boolean) => {
    setMarkupConfig(prev => ({ ...prev, [field]: value }));
    setSaveStatus(null); // Clear saved indicator on change
  }, []);

  // Save markup config to database
  const saveMarkup = useCallback(async () => {
    setSaving(true);
    setSaveStatus(null);
    try {
      const res = await fetch(`/api/estimate/${id}/markup`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ markupConfig }),
      });
      const data = await res.json();
      if (data.success) {
        setSaveStatus("Saved ✓");
      } else {
        setSaveStatus(`Error: ${data.error}`);
      }
    } catch {
      setSaveStatus("Failed to save");
    } finally {
      setSaving(false);
    }
  }, [id, markupConfig]);

  // Export CSV
  const exportCSV = useCallback((exportView: "contractor" | "customer" | "subcontractor") => {
    const tokenParam = exportView === "customer" && shareToken
      ? `&shareToken=${encodeURIComponent(shareToken)}`
      : "";

    window.open(`/api/estimate/${id}/export?view=${exportView}&format=csv${tokenParam}`, "_blank");
  }, [id, shareToken]);

  const generateEmailDraft = useCallback((provider: "gmail" | "outlook" | "mailto") => {
    if (!estimate) return;
    const totalAmount = estimate.total || estimate.subtotal || 0;
    const subject = encodeURIComponent(`Estimate for ${estimate.projectName}`);
    
    let bodyText = `Hi there,\n\nHere is the estimate for ${estimate.projectName}.\n\n`;
    bodyText += `Total Estimate: ${fmtFull(totalAmount)}\n`;
    if (estimate.lowRange && estimate.highRange) {
      bodyText += `Confidence Range: ${fmtFull(estimate.lowRange)} - ${fmtFull(estimate.highRange)}\n`;
    }
    bodyText += `\nLine items: ${estimate.lineItems.length}\n`;
    
    const customerUrl = typeof window !== "undefined" ? `${window.location.origin}/share/${shareToken || id}?view=customer` : "";
    if (customerUrl) {
      bodyText += `\nView your detailed estimate here: ${customerUrl}\n`;
    }
    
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
  }, [estimate, shareToken, id]);

  const customerSharePath = `/share/${shareToken || id}?view=customer`;
  const contractorSharePath = `/share/${id}?view=contractor`;

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-slate-400">Loading estimate...</p>
        </div>
      </div>
    );
  }

  if (error || !estimate) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-white mb-2">Estimate Not Found</h2>
          <p className="text-slate-400">This estimate link may have expired or is invalid.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="bg-slate-900/80 border-b border-white/5 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img
              src="/buildbid-logo.jpg"
              alt="BuildBid"
              className="w-10 h-10 rounded-lg object-cover ring-1 ring-blue-500/40"
            />
            <div>
              <span className="text-xl font-bold text-white tracking-tight">BuildBid</span>
              <span className="text-xs text-slate-500 ml-2 hidden sm:inline">Enterprise Estimation Platform</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {/* Contractor / Customer toggle */}
            <div className="flex bg-slate-800 rounded-lg p-0.5 border border-slate-700/50">
              <button
                onClick={() => canUseView("contractor") && setViewMode("contractor")}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                  viewMode === "contractor"
                    ? "bg-amber-600 text-white shadow-lg"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                🔧 Contractor
              </button>
              <button
                onClick={() => canUseView("customer") && setViewMode("customer")}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                  viewMode === "customer"
                    ? "bg-blue-600 text-white shadow-lg"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                👤 Customer
              </button>
              <button
                onClick={() => canUseView("subcontractor") && setViewMode("subcontractor")}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                  viewMode === "subcontractor"
                    ? "bg-violet-600 text-white shadow-lg"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                🧰 Subcontractor
              </button>
            </div>
            <button
              onClick={() => exportCSV("customer")}
              className="px-3 py-1.5 bg-slate-800 text-slate-200 text-xs rounded-lg border border-slate-700 hover:bg-slate-700"
              title="Download customer-safe CSV"
            >
              ⬇ Customer CSV
            </button>
            <button
              onClick={() => window.print()}
              className="hidden sm:inline-flex px-3 py-1.5 bg-slate-800 text-slate-200 text-xs rounded-lg border border-slate-700 hover:bg-slate-700"
              title="Print or Save as PDF"
            >
              📄 PDF
            </button>
            <button
              onClick={() => generateEmailDraft("gmail")}
              className="hidden sm:inline-flex px-3 py-1.5 bg-red-500/10 text-red-400 text-xs rounded-lg border border-red-500/20 hover:bg-red-500/20"
              title="Draft Email in Gmail"
            >
              📧 Gmail
            </button>
            <button
              onClick={() => generateEmailDraft("outlook")}
              className="hidden sm:inline-flex px-3 py-1.5 bg-blue-500/10 text-blue-400 text-xs rounded-lg border border-blue-500/20 hover:bg-blue-500/20"
              title="Draft Email in Outlook"
            >
              📧 Outlook
            </button>
            {isPublicShare && (
              <span className="hidden sm:inline-flex px-2 py-1 rounded bg-blue-500/10 text-blue-300 text-xs border border-blue-500/30">
                Public Token View
              </span>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <div className="bg-gradient-to-b from-slate-900 to-slate-950 border-b border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 sm:py-10">
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 sm:gap-6">
            <div>
              <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold text-white mb-2">
                {estimate.projectName}
              </h1>
              <p className="text-slate-400 text-sm">
                Generated {new Date(estimate.createdAt).toLocaleDateString("en-US", {
                  year: "numeric", month: "long", day: "numeric",
                })}
                {viewMode === "contractor" && (
                  <span className="ml-2 px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 text-xs border border-amber-500/20">
                    Internal View
                  </span>
                )}
              </p>
            </div>
            <div className="flex flex-col items-end gap-1">
              <div className="text-3xl sm:text-4xl font-bold text-white">
                {viewMode === "subcontractor" ? "Scope Only" : fmtFull(totalWithMarkup)}
              </div>
              {viewMode === "contractor" && (
                <div className="text-sm text-emerald-400 font-mono">
                  Base: {fmtFull(subtotal)} · Markup: {fmtFull(markupDollar)} ({fmtPct(totalMarkupPct)})
                </div>
              )}
              <div className="text-xs text-slate-500">
                {estimate.lineItems.length} line items
                {viewMode === "contractor" && ` · Profit: ${fmtFull(profitDollar)}`}
                {viewMode === "subcontractor" && " · Add your pricing below"}
              </div>
            </div>
          </div>

          {/* Markup Editor (contractor only) */}
          {viewMode === "contractor" && (
            <div className="mt-4">
              <button
                onClick={() => setShowMarkupEditor(!showMarkupEditor)}
                className="text-sm text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1"
              >
                {showMarkupEditor ? "▼" : "▶"} Edit Markup & Pricing
              </button>
              {showMarkupEditor && (
                <div className="mt-3 bg-slate-800/50 border border-slate-700 rounded-xl p-4 sm:p-6 space-y-4">
                  <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
                    {([
                      { key: "overhead" as const, label: "Overhead", icon: "🏢" },
                      { key: "profit" as const, label: "Profit", icon: "💰" },
                      { key: "bond_insurance" as const, label: "Bond/Ins", icon: "🛡️" },
                      { key: "contingency" as const, label: "Contingency", icon: "⚠️" },
                      { key: "mobilization" as const, label: "Mobilization", icon: "🚛" },
                    ]).map(({ key, label, icon }) => (
                      <div key={key} className="space-y-1">
                        <label className="text-xs text-slate-400 font-medium block">{icon} {label}</label>
                        <div className="flex items-center gap-1">
                          <input
                            type="number"
                            step="0.5"
                            min="0"
                            max="50"
                            value={markupConfig[key]}
                            onChange={e => updateMarkup(key, parseFloat(e.target.value) || 0)}
                            className="w-full px-3 py-2 bg-slate-900 border border-slate-600 rounded-lg text-white text-sm font-mono focus:outline-none focus:border-blue-500"
                          />
                          <span className="text-slate-500 text-sm">%</span>
                        </div>
                        <div className="text-xs text-slate-500 font-mono">
                          {fmtFull(subtotal * (markupConfig[key] / 100))}
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Distribution toggle */}
                  <div className="flex items-center justify-between border-t border-slate-700 pt-4">
                    <div>
                      <p className="text-sm text-white font-medium">Distribute markup evenly</p>
                      <p className="text-xs text-slate-500">Bake markup into each line item&apos;s unit cost instead of showing as separate items</p>
                    </div>
                    <button
                      onClick={() => updateMarkup("distributeEvenly", !markupConfig.distributeEvenly)}
                      className={`relative w-12 h-6 rounded-full transition-colors ${
                        markupConfig.distributeEvenly ? "bg-blue-600" : "bg-slate-600"
                      }`}
                    >
                      <div className={`absolute top-0.5 w-5 h-5 bg-white rounded-full transition-transform ${
                        markupConfig.distributeEvenly ? "translate-x-6" : "translate-x-0.5"
                      }`} />
                    </button>
                  </div>

                  {/* Summary row */}
                  <div className="flex flex-wrap items-center justify-between bg-slate-900/50 rounded-lg p-3 border border-slate-700/50 gap-2">
                    <div className="text-sm text-slate-300">
                      Total Markup: <span className="text-white font-bold">{fmtPct(totalMarkupPct)}</span>
                    </div>
                    <div className="text-sm text-slate-300">
                      Sell Price: <span className="text-blue-400 font-bold">{fmtFull(totalWithMarkup)}</span>
                    </div>
                    <div className="text-sm text-slate-300">
                      Margin: <span className="text-emerald-400 font-bold">{fmtPct((markupDollar / totalWithMarkup) * 100)}</span>
                    </div>
                  </div>

                  {/* Save + Export row */}
                  <div className="flex flex-wrap items-center gap-2 border-t border-slate-700 pt-4">
                    <button
                      onClick={saveMarkup}
                      disabled={saving}
                      className="px-4 py-2 bg-blue-600 text-white text-sm font-semibold rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
                    >
                      {saving ? "Saving..." : "💾 Save Markup"}
                    </button>
                    {saveStatus && (
                      <span className={`text-xs ${saveStatus.startsWith("Saved") ? "text-emerald-400" : "text-red-400"}`}>
                        {saveStatus}
                      </span>
                    )}
                    <div className="flex-1" />
                    <button
                      onClick={() => exportCSV("contractor")}
                      className="px-3 py-1.5 bg-slate-700 text-slate-300 text-xs font-medium rounded-lg hover:bg-slate-600 transition-colors"
                    >
                      📊 Export Contractor CSV
                    </button>
                    <button
                      onClick={() => exportCSV("customer")}
                      className="px-3 py-1.5 bg-slate-700 text-slate-300 text-xs font-medium rounded-lg hover:bg-slate-600 transition-colors"
                    >
                      📄 Export Customer CSV
                    </button>
                    <button
                      onClick={() => exportCSV("subcontractor")}
                      className="px-3 py-1.5 bg-slate-700 text-slate-300 text-xs font-medium rounded-lg hover:bg-slate-600 transition-colors"
                    >
                      🧰 Export Subcontractor CSV
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* View Tabs */}
          <div className="flex gap-1 mt-6 sm:mt-8 bg-slate-800/80 rounded-xl p-1.5 w-full overflow-x-auto border border-slate-700/50">
            {(["estimate", "materials", "3d"] as const).map((view) => (
              <button
                key={view}
                onClick={() => setActiveView(view)}
                className={`flex-1 min-w-[100px] flex-shrink-0 px-3 sm:px-4 py-3 rounded-lg text-sm font-semibold transition-all ${
                  activeView === view
                    ? "bg-blue-600 text-white shadow-lg shadow-blue-600/25"
                    : "text-slate-300 hover:text-white hover:bg-slate-700/50"
                }`}
              >
                {view === "estimate" ? "📋 Estimate" : view === "materials" ? "📦 Materials" : "🏗️ 3D View"}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        {activeView === "estimate" && (
          <div className="space-y-8">
            {/* Summary Cards */}
            <div className={`grid ${viewMode === "contractor" ? "grid-cols-2 md:grid-cols-5" : "grid-cols-2 md:grid-cols-3"} gap-3 sm:gap-4`}>
              {viewMode === "contractor" ? (
                <>
                  <SummaryCard label="Base Cost" value={fmtFull(subtotal)} />
                  <SummaryCard label="Markup" value={`${fmtPct(totalMarkupPct)} / ${fmtFull(markupDollar)}`} accent />
                  <SummaryCard label="Profit" value={fmtFull(profitDollar)} color="emerald" />
                  <SummaryCard label="Sell Price" value={fmtFull(totalWithMarkup)} color="blue" />
                  <SummaryCard label="Margin" value={fmtPct((markupDollar / totalWithMarkup) * 100)} color="amber" />
                </>
              ) : viewMode === "customer" ? (
                <>
                  <SummaryCard label="Total Estimate" value={fmtFull(totalWithMarkup)} color="blue" />
                  <SummaryCard label="Line Items" value={estimate.lineItems.length.toString()} />
                  <SummaryCard label="Categories" value={Object.keys(categories).length.toString()} />
                </>
              ) : (
                <>
                  <SummaryCard label="Scope Items" value={estimate.lineItems.length.toString()} color="blue" />
                  <SummaryCard label="Categories" value={Object.keys(categories).length.toString()} />
                  <SummaryCard label="Pricing" value="Enter Your Quote" color="amber" />
                </>
              )}
            </div>

            {/* Revenue Breakdown (contractor only) */}
            {viewMode === "contractor" && !markupConfig.distributeEvenly && (
              <div className="bg-slate-900/50 border border-white/5 rounded-xl p-4 sm:p-6">
                <h2 className="text-lg font-bold text-white mb-4">💰 Revenue Breakdown</h2>
                <div className="space-y-2">
                  {([
                    { label: "Material & Labor (Base)", value: subtotal, color: "bg-slate-600" },
                    { label: `Overhead (${fmtPct(markupConfig.overhead)})`, value: overheadDollar, color: "bg-blue-600" },
                    { label: `Profit (${fmtPct(markupConfig.profit)})`, value: profitDollar, color: "bg-emerald-600" },
                    { label: `Bond & Insurance (${fmtPct(markupConfig.bond_insurance)})`, value: bondDollar, color: "bg-purple-600" },
                    { label: `Contingency (${fmtPct(markupConfig.contingency)})`, value: contingencyDollar, color: "bg-amber-600" },
                    { label: `Mobilization (${fmtPct(markupConfig.mobilization)})`, value: mobilizationDollar, color: "bg-cyan-600" },
                  ]).map((row, i) => (
                    <div key={i} className="flex items-center gap-3">
                      <div className="w-48 text-sm text-slate-300 font-medium truncate">{row.label}</div>
                      <div className="flex-1">
                        <div className="h-7 bg-slate-800 rounded overflow-hidden">
                          <div
                            className={`h-full ${row.color} rounded flex items-center px-2`}
                            style={{ width: `${Math.max(2, (row.value / totalWithMarkup) * 100)}%` }}
                          >
                            <span className="text-xs font-bold text-white whitespace-nowrap">{fmtFull(row.value)}</span>
                          </div>
                        </div>
                      </div>
                      <div className="text-xs text-slate-500 w-14 text-right font-mono">
                        {fmtPct((row.value / totalWithMarkup) * 100)}
                      </div>
                    </div>
                  ))}
                  <div className="flex items-center gap-3 border-t border-slate-700 pt-2 mt-2">
                    <div className="w-48 text-sm text-white font-bold">Total Revenue</div>
                    <div className="flex-1" />
                    <div className="text-sm text-white font-bold font-mono">{fmtFull(totalWithMarkup)}</div>
                  </div>
                </div>
              </div>
            )}

            {/* Category Breakdown */}
            <div className="bg-slate-900/50 border border-white/5 rounded-xl p-4 sm:p-6">
              <h2 className="text-lg sm:text-xl font-bold text-white mb-4">Cost Breakdown by Category</h2>
              <div className="space-y-3">
                {catTotals.map((cat) => (
                  <div key={cat.name} className="flex items-center gap-3 sm:gap-4">
                    <div className="w-24 sm:w-32 text-sm text-slate-300 font-medium truncate">{cat.name}</div>
                    <div className="flex-1">
                      <div className="h-8 bg-slate-800 rounded-lg overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-blue-600 to-blue-400 rounded-lg flex items-center px-3"
                          style={{ width: viewMode === "subcontractor" ? "100%" : `${(cat.markedUpCost / maxCatTotal) * 100}%`, minWidth: "60px" }}
                        >
                          <span className="text-xs font-bold text-white whitespace-nowrap">
                            {viewMode === "subcontractor" ? `${cat.count} items` : fmtFull(viewMode === "customer" ? cat.markedUpCost : cat.baseCost)}
                          </span>
                        </div>
                      </div>
                    </div>
                    <div className="text-xs text-slate-500 w-16 text-right">{cat.count} items</div>
                    {viewMode === "contractor" && (
                      <div className="text-xs text-emerald-400 w-20 text-right font-mono hidden sm:block">
                        +{fmtFull(cat.markedUpCost - cat.baseCost)}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Line Items Table */}
            <div className="bg-slate-900/50 border border-white/5 rounded-xl overflow-hidden">
              <div className="px-4 sm:px-6 py-4 border-b border-white/5 flex items-center justify-between">
                <h2 className="text-lg sm:text-xl font-bold text-white">
                  {viewMode === "contractor" ? "Detailed Cost Breakdown" : "Detailed Line Items"}
                </h2>
                {viewMode === "contractor" && markupConfig.distributeEvenly && (
                  <span className="text-xs text-amber-400 bg-amber-400/10 px-2 py-1 rounded border border-amber-400/20">
                    Markup distributed into unit costs
                  </span>
                )}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/5">
                      <th className="px-4 sm:px-6 py-3 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider">Description</th>
                      <th className="px-3 sm:px-4 py-3 text-right text-xs font-semibold text-slate-400 uppercase tracking-wider">Qty</th>
                      <th className="px-3 sm:px-4 py-3 text-center text-xs font-semibold text-slate-400 uppercase tracking-wider">Unit</th>
                      {viewMode === "contractor" && !markupConfig.distributeEvenly && (
                        <th className="px-3 py-3 text-right text-xs font-semibold text-slate-400 uppercase tracking-wider hidden sm:table-cell">Base Cost</th>
                      )}
                      <th className="px-3 sm:px-4 py-3 text-right text-xs font-semibold text-slate-400 uppercase tracking-wider">
                        {viewMode === "subcontractor" ? "Your Unit Price" : viewMode === "contractor" && !markupConfig.distributeEvenly ? "Unit Cost" : "Unit Price"}
                      </th>
                      <th className="px-3 sm:px-4 py-3 text-right text-xs font-semibold text-slate-400 uppercase tracking-wider">
                        {viewMode === "subcontractor" ? "Your Total" : viewMode === "contractor" ? "Sell Price" : "Total"}
                      </th>
                      {viewMode === "contractor" && (
                        <th className="px-3 py-3 text-right text-xs font-semibold text-emerald-400 uppercase tracking-wider hidden sm:table-cell">Profit</th>
                      )}
                      {viewMode === "customer" && (
                        <th className="px-3 py-3 text-center text-xs font-semibold text-slate-400 uppercase tracking-wider hidden sm:table-cell">Confidence</th>
                      )}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {markedUpItems.map((item, idx) => (
                      <tr key={item.id || idx} className="hover:bg-slate-800/30 transition-colors">
                        <td className="px-4 sm:px-6 py-3 sm:py-4">
                          <div className="text-sm text-white font-medium">{item.description}</div>
                          {item.category && (
                            <div className="text-xs text-slate-500 mt-0.5">{item.category}</div>
                          )}
                        </td>
                        <td className="px-3 sm:px-4 py-3 text-right text-sm text-slate-300 font-mono">
                          {item.quantity.toLocaleString()}
                        </td>
                        <td className="px-3 sm:px-4 py-3 text-center text-sm text-slate-400">{item.unit}</td>
                        {viewMode === "contractor" && !markupConfig.distributeEvenly && (
                          <td className="px-3 py-3 text-right text-sm text-slate-400 font-mono hidden sm:table-cell">
                            ${item.unitCost.toLocaleString("en-US", { minimumFractionDigits: 2 })}
                          </td>
                        )}
                        <td className="px-3 sm:px-4 py-3 text-right text-sm text-slate-300 font-mono">
                          {viewMode === "subcontractor"
                            ? <span className="text-slate-500 italic">__________</span>
                            : viewMode === "customer" || markupConfig.distributeEvenly
                              ? `$${item.markedUpUnitCost.toLocaleString("en-US", { minimumFractionDigits: 2 })}`
                              : `$${item.unitCost.toLocaleString("en-US", { minimumFractionDigits: 2 })}`
                          }
                        </td>
                        <td className="px-3 sm:px-4 py-3 text-right text-sm text-white font-mono font-semibold">
                          {viewMode === "subcontractor"
                            ? <span className="text-slate-500 italic">__________</span>
                            : viewMode === "customer" || markupConfig.distributeEvenly
                              ? fmtFull(item.markedUpTotal)
                              : fmtFull(item.totalCost)
                          }
                        </td>
                        {viewMode === "contractor" && (
                          <td className="px-3 py-3 text-right text-sm text-emerald-400 font-mono hidden sm:table-cell">
                            +{fmtFull(item.profitAmount)}
                          </td>
                        )}
                        {viewMode === "customer" && (
                          <td className="px-3 py-3 text-center hidden sm:table-cell">
                            {item.confidence != null && (
                              <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-semibold ${
                                item.confidence >= 0.8 ? "bg-emerald-500/10 text-emerald-400" :
                                item.confidence >= 0.6 ? "bg-yellow-500/10 text-yellow-400" :
                                "bg-red-500/10 text-red-400"
                              }`}>
                                {Math.round(item.confidence * 100)}%
                              </span>
                            )}
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    {/* Subtotal */}
                    <tr className="border-t-2 border-blue-500/30 bg-slate-900/80">
                      <td colSpan={viewMode === "contractor" && !markupConfig.distributeEvenly ? 4 : 3} className="px-4 sm:px-6 py-3 text-right text-sm font-semibold text-slate-300 hidden sm:table-cell">
                        {viewMode === "contractor" ? "Direct Cost Subtotal" : viewMode === "subcontractor" ? "Subcontractor Pricing" : "Subtotal"}
                      </td>
                      <td className="px-4 sm:px-6 py-3 text-right text-sm font-semibold text-slate-300 sm:hidden" colSpan={2}>
                        {viewMode === "contractor" ? "Direct Cost" : viewMode === "subcontractor" ? "Sub Pricing" : "Subtotal"}
                      </td>
                      <td className="px-3 sm:px-4 py-3 text-right text-sm font-bold text-white font-mono">
                        {viewMode === "subcontractor"
                          ? "—"
                          : viewMode === "customer" || markupConfig.distributeEvenly
                            ? fmtFull(totalWithMarkup)
                            : fmtFull(subtotal)
                        }
                      </td>
                      {viewMode === "contractor" && <td className="hidden sm:table-cell" />}
                      {viewMode === "customer" && <td className="hidden sm:table-cell" />}
                    </tr>

                    {/* Markup line items (contractor + not distributed) */}
                    {viewMode === "contractor" && !markupConfig.distributeEvenly && (
                      <>
                        {([
                          { label: `Overhead (${fmtPct(markupConfig.overhead)})`, value: overheadDollar },
                          { label: `Profit (${fmtPct(markupConfig.profit)})`, value: profitDollar },
                          { label: `Bond & Insurance (${fmtPct(markupConfig.bond_insurance)})`, value: bondDollar },
                          { label: `Contingency (${fmtPct(markupConfig.contingency)})`, value: contingencyDollar },
                          { label: `Mobilization (${fmtPct(markupConfig.mobilization)})`, value: mobilizationDollar },
                        ]).filter(r => r.value > 0).map((row, i) => (
                          <tr key={i} className="bg-slate-900/80">
                            <td colSpan={4} className="px-4 sm:px-6 py-2 text-right text-sm text-slate-400 hidden sm:table-cell">
                              {row.label}
                            </td>
                            <td colSpan={2} className="px-4 sm:px-6 py-2 text-right text-sm text-slate-400 sm:hidden">
                              {row.label}
                            </td>
                            <td className="px-3 sm:px-4 py-2 text-right text-sm text-slate-400 font-mono">
                              {fmtFull(row.value)}
                            </td>
                            <td className="hidden sm:table-cell" />
                          </tr>
                        ))}
                      </>
                    )}

                    {/* Grand total */}
                    <tr className="bg-blue-600/10">
                      <td colSpan={viewMode === "contractor" && !markupConfig.distributeEvenly ? 4 : 3} className="px-4 sm:px-6 py-4 text-right text-lg font-bold text-white hidden sm:table-cell">
                        {viewMode === "contractor" ? "Total Revenue" : viewMode === "subcontractor" ? "Your Quote Total" : "Total Estimate"}
                      </td>
                      <td colSpan={2} className="px-4 sm:px-6 py-4 text-right text-lg font-bold text-white sm:hidden">
                        Total
                      </td>
                      <td className="px-3 sm:px-4 py-4 text-right text-lg font-bold text-blue-400 font-mono">
                        {fmtFull(totalWithMarkup)}
                      </td>
                      {viewMode === "contractor" && (
                        <td className="px-3 py-4 text-right text-sm text-emerald-400 font-mono font-bold hidden sm:table-cell">
                          +{fmtFull(profitDollar)}
                        </td>
                      )}
                      {viewMode === "customer" && <td className="hidden sm:table-cell" />}
                    </tr>
                  </tfoot>
                </table>
              </div>
            </div>

            {/* Share Links (contractor only) */}
            {viewMode === "contractor" && (
              <div className="bg-slate-900/50 border border-white/5 rounded-xl p-4 sm:p-6">
                <h2 className="text-lg font-bold text-white mb-3">🔗 Share Links</h2>
                <div className="space-y-2">
                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-2">
                    <span className="text-sm text-slate-400 w-32">Customer Link:</span>
                    <code className="text-sm text-blue-400 bg-slate-800 px-3 py-1.5 rounded font-mono break-all">
                      {typeof window !== "undefined" ? `${window.location.origin}${customerSharePath}` : customerSharePath}
                    </code>
                    <button
                      onClick={() => navigator.clipboard.writeText(`${window.location.origin}${customerSharePath}`)}
                      className="px-3 py-1.5 bg-blue-600 text-white text-xs rounded hover:bg-blue-700 whitespace-nowrap"
                    >
                      Copy
                    </button>
                  </div>
                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-2">
                    <span className="text-sm text-slate-400 w-32">Contractor Link:</span>
                    <code className="text-sm text-amber-400 bg-slate-800 px-3 py-1.5 rounded font-mono break-all">
                      {typeof window !== "undefined" ? `${window.location.origin}${contractorSharePath}` : contractorSharePath}
                    </code>
                    <button
                      onClick={() => navigator.clipboard.writeText(`${window.location.origin}${contractorSharePath}`)}
                      className="px-3 py-1.5 bg-amber-600 text-white text-xs rounded hover:bg-amber-700 whitespace-nowrap"
                    >
                      Copy
                    </button>
                  </div>
                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-2">
                    <span className="text-sm text-slate-400 w-32">Sub Link:</span>
                    <code className="text-sm text-violet-400 bg-slate-800 px-3 py-1.5 rounded font-mono break-all">
                      {typeof window !== "undefined" ? `${window.location.origin}/share/${id}?view=subcontractor` : `/share/${id}?view=subcontractor`}
                    </code>
                    <button
                      onClick={() => navigator.clipboard.writeText(`${window.location.origin}/share/${id}?view=subcontractor`)}
                      className="px-3 py-1.5 bg-violet-600 text-white text-xs rounded hover:bg-violet-700 whitespace-nowrap"
                    >
                      Copy
                    </button>
                  </div>
                </div>
                <p className="text-xs text-slate-500 mt-3">Customer link hides markup breakdown, profit margins, and base costs.</p>
              </div>
            )}
          </div>
        )}

        {activeView === "materials" && (
          <MaterialsView items={estimate.lineItems} viewMode={viewMode} markupMultiplier={markupMultiplier} />
        )}

        {activeView === "3d" && (
          <ThreeDView projectName={estimate.projectName} lineItems={estimate.lineItems} estimateId={estimate.id} rooms={estimate.rooms} />
        )}
      </div>

      {/* Footer */}
      <footer className="border-t border-white/5 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <img src="/logo.jpg" alt="BuildBid" className="w-8 h-8 rounded" />
              <div>
                <span className="text-sm font-bold text-white">BuildBid</span>
                <span className="text-xs text-slate-500 ml-2">Enterprise Construction Estimation</span>
              </div>
            </div>
            <div className="text-xs text-slate-500 text-center">
              This estimate was generated by BuildBid AI. All pricing reflects 2025-2026 market rates.
              <br />
              Accuracy may vary — always verify with local subcontractor quotes.
            </div>
            <a href="https://buildbid.app" className="px-4 py-2 bg-blue-600 text-white text-sm font-semibold rounded-lg hover:bg-blue-700 transition-colors">
              Get Your Estimate →
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}

function SummaryCard({ label, value, accent, color }: { label: string; value: string; accent?: boolean; color?: string }) {
  const textColor = color === "emerald" ? "text-emerald-400" : color === "blue" ? "text-blue-400" : color === "amber" ? "text-amber-400" : accent ? "text-blue-400" : "text-white";
  return (
    <div className="bg-slate-900/50 border border-white/5 rounded-xl p-3 sm:p-4">
      <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mb-1">{label}</div>
      <div className={`text-xl sm:text-2xl font-bold ${textColor}`}>{value}</div>
    </div>
  );
}

function ThreeDView({ projectName, lineItems, estimateId, rooms }: { projectName: string; lineItems: LineItem[]; estimateId: string; rooms?: any[] }) {
  const [renderUrl, setRenderUrl] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [subView, setSubView] = useState<"site" | "materials">("site");

  const generateRender = async () => {
    setGenerating(true);
    try {
      const res = await fetch("/api/vision/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          projectName,
          lineItems: lineItems.map(i => ({
            description: i.description, quantity: i.quantity, unit: i.unit, unitCost: i.unitCost, totalCost: i.totalCost,
          })),
          style: "aerial_photo",
        }),
      });
      const data = await res.json();
      if (data.image) setRenderUrl(data.image);
    } catch (e) {
      console.error("Render failed:", e);
    } finally {
      setGenerating(false);
    }
  };

  const projectType = lineItems.some(i => {
    const d = i.description.toLowerCase();
    return d.includes("pipe") || d.includes("sewer") || d.includes("manhole") || d.includes("storm");
  }) ? "civil" as const : "residential" as const;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div className="flex gap-1 bg-slate-800/50 rounded-lg p-1">
          <button onClick={() => setSubView("site")} className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${subView === "site" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}>
            🏗️ Interactive Site Model
          </button>
          <button onClick={() => setSubView("materials")} className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${subView === "materials" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}>
            📦 Materials BOM
          </button>
        </div>
        <button onClick={generateRender} disabled={generating} className="px-4 py-2 bg-slate-800 text-slate-300 text-sm font-medium rounded-lg hover:bg-slate-700 disabled:opacity-50 transition-colors border border-slate-700">
          {generating ? "Generating..." : "🎨 AI Render"}
        </button>
      </div>
      {subView === "site" && lineItems.length > 0 && (
        <Site3DViewer lineItems={lineItems} projectName={projectName} projectType={projectType} rooms={rooms} />
      )}
      {subView === "materials" && lineItems.length > 0 && (
        <BOM3DViewer lineItems={lineItems.map(i => ({ id: i.id, description: i.description, quantity: i.quantity, unit: i.unit, unitCost: i.unitCost, totalCost: i.totalCost, confidence: i.confidence ?? 0.85, category: i.category || "General", source: (i.source || "ai") as "ai" })) as any} projectName={projectName} />
      )}
      {renderUrl && (
        <div className="bg-slate-900/50 border border-white/5 rounded-xl overflow-hidden">
          <div className="px-6 py-3 border-b border-white/5 flex items-center justify-between">
            <span className="text-sm font-semibold text-white">AI-Generated Site Render</span>
            <span className="text-xs text-slate-500">Powered by Gemini 3.1 Pro</span>
          </div>
          <img src={renderUrl} alt={`${projectName} render`} className="w-full" />
        </div>
      )}
    </div>
  );
}

function MaterialsView({ items, viewMode, markupMultiplier }: { items: LineItem[]; viewMode: "contractor" | "customer" | "subcontractor"; markupMultiplier: number }) {
  const sortedItems = [...items].sort((a, b) => b.totalCost - a.totalCost);
  const totalCost = items.reduce((s, i) => s + i.totalCost, 0);
  const isCustomer = viewMode === "customer";
  const isSubcontractor = viewMode === "subcontractor";

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold text-white">📦 Bill of Materials</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sortedItems.map((item, idx) => {
          const displayCost = isCustomer ? Math.round(item.totalCost * markupMultiplier) : item.totalCost;
          const displayUnitCost = isCustomer ? item.unitCost * markupMultiplier : item.unitCost;
          const displayTotal = isCustomer ? Math.round(totalCost * markupMultiplier) : totalCost;
          const pct = (displayCost / displayTotal) * 100;
          return (
            <div key={item.id || idx} className="bg-slate-900/50 border border-white/5 rounded-xl p-5 hover:border-blue-500/30 transition-all group">
              <div className="flex items-start justify-between mb-3">
                <h3 className="text-sm font-semibold text-white group-hover:text-blue-300 transition-colors leading-tight">
                  {item.description}
                </h3>
                <span className="text-xs text-slate-500 ml-2 whitespace-nowrap">{isSubcontractor ? "Scope item" : `${pct.toFixed(1)}%`}</span>
              </div>
              <div className="flex items-end justify-between">
                <div>
                  <div className="text-xs text-slate-500">
                    {item.quantity.toLocaleString()} {item.unit}
                    {!isSubcontractor && (
                      <span> × ${displayUnitCost.toLocaleString("en-US", { minimumFractionDigits: 2 })}</span>
                    )}
                  </div>
                </div>
                <div className="text-lg font-bold text-white font-mono">{isSubcontractor ? "Quote: ________" : fmtFull(displayCost)}</div>
              </div>
              <div className="mt-3 h-2 bg-slate-800 rounded-full overflow-hidden">
                <div className="h-full bg-gradient-to-r from-blue-600 to-cyan-400 rounded-full" style={{ width: isSubcontractor ? "100%" : `${pct}%`, minWidth: "4px" }} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
