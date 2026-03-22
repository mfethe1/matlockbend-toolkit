"use client";

import { useEffect, useState, useMemo, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";

interface VerifyLineItem {
  id: string;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  total: number;
  confidence_score: number;
  source_page: string;
  ai_reasoning: string;
  flags: string[];
  status: "pending_review" | "approved" | "flagged";
  verified_by: string | null;
}

interface EstimateData {
  id: string;
  project_name: string;
  data: {
    totalCost: number;
    line_items: VerifyLineItem[];
  };
}

function ConfidenceBar({ score }: { score: number }) {
  const color =
    score >= 90
      ? "bg-green-500"
      : score >= 75
      ? "bg-yellow-500"
      : "bg-red-500";
  return (
    <div className="flex items-center gap-2 min-w-[100px]">
      <div className="flex-1 h-2 bg-slate-700 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full`} style={{ width: `${score}%` }} />
      </div>
      <span className={`text-xs font-mono ${score < 75 ? "text-red-400" : score < 90 ? "text-yellow-400" : "text-green-400"}`}>
        {score}%
      </span>
    </div>
  );
}

function FlagBadges({
  flags,
  onSpecClick,
  onGenerateRfi,
  generatingRfi,
}: {
  flags: string[];
  onSpecClick?: () => void;
  onGenerateRfi?: () => void;
  generatingRfi?: boolean;
}) {
  const hasRfiFlag = flags.includes("SPEC_CONTRADICTION") || flags.includes("NIC_RISK");
  return (
    <div className="flex flex-wrap gap-1">
      {flags.map((flag) => {
        switch (flag) {
          case "SPEC_CONTRADICTION":
            return (
              <button
                key={flag}
                onClick={onSpecClick}
                className="px-2 py-0.5 text-[10px] font-bold bg-orange-500/20 text-orange-400 border border-orange-500/30 rounded-full hover:bg-orange-500/30 transition-colors cursor-pointer"
              >
                Spec Conflict
              </button>
            );
          case "NIC_RISK":
            return (
              <span
                key={flag}
                className="px-2 py-0.5 text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/30 rounded-full"
              >
                NIC Risk
              </span>
            );
          case "ADDENDUM_CHANGED":
            return (
              <span
                key={flag}
                className="px-2 py-0.5 text-[10px] font-bold bg-blue-500/20 text-blue-400 border border-blue-500/30 rounded-full"
              >
                Changed in Addendum 2
              </span>
            );
          case "LOW_CONFIDENCE":
            return (
              <span
                key={flag}
                className="px-2 py-0.5 text-[10px] font-bold bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 rounded-full"
              >
                Low Confidence
              </span>
            );
          default:
            return null;
        }
      })}
      {hasRfiFlag && onGenerateRfi && (
        <button
          onClick={(e) => { e.stopPropagation(); onGenerateRfi(); }}
          disabled={generatingRfi}
          className="px-2 py-0.5 text-[10px] font-bold bg-blue-500/20 text-blue-400 border border-blue-500/30 rounded-full hover:bg-blue-500/30 transition-colors cursor-pointer disabled:opacity-50"
        >
          {generatingRfi ? "Generating..." : "Generate RFI →"}
        </button>
      )}
    </div>
  );
}

function SpecModal({ onClose }: { onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl p-8 max-w-lg w-full mx-4 shadow-2xl">
        <h3 className="text-xl font-bold text-white mb-4">Specification Contradiction Detected</h3>
        <div className="grid grid-cols-2 gap-4 mb-6">
          <div className="p-4 bg-slate-800 rounded-xl border border-slate-700">
            <p className="text-xs text-slate-500 uppercase font-bold tracking-wider mb-2">Blueprint Says</p>
            <p className="text-2xl font-bold text-blue-400">3000 PSI</p>
            <p className="text-xs text-slate-500 mt-1">Sheet C-4, Note 7</p>
          </div>
          <div className="p-4 bg-slate-800 rounded-xl border border-orange-500/30">
            <p className="text-xs text-slate-500 uppercase font-bold tracking-wider mb-2">Spec Book Says</p>
            <p className="text-2xl font-bold text-orange-400">4000 PSI</p>
            <p className="text-xs text-slate-500 mt-1">Section 32 13 13</p>
          </div>
        </div>
        <p className="text-sm text-slate-400 mb-6">
          The concrete mix design on the civil drawings conflicts with the project specifications.
          This must be resolved via RFI before bidding. Using the lower strength (3000 PSI) would save
          ~$0.40/SF but risks non-compliance.
        </p>
        <button
          onClick={onClose}
          className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl font-bold transition-colors"
        >
          Understood — Will Review
        </button>
      </div>
    </div>
  );
}

function SecurityAuditModal({
  item,
  onProceed,
  onClose,
}: {
  item: { id: string; description: string; total: number; elapsed: number };
  onProceed: () => void;
  onClose: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 border border-red-500/40 rounded-2xl p-8 max-w-lg w-full mx-4 shadow-2xl shadow-red-500/10">
        <h3 className="text-xl font-bold text-red-400 mb-4">🔒 Security Audit Required</h3>
        <div className="p-4 bg-red-500/10 border border-red-500/20 rounded-xl mb-4">
          <p className="text-xs text-red-400 uppercase font-bold tracking-wider mb-2">High-Value Item Flagged</p>
          <p className="text-lg font-bold text-white">{item.description}</p>
          <p className="text-2xl font-mono font-bold text-red-400 mt-1">
            ${item.total.toLocaleString()}
          </p>
        </div>
        <div className="p-3 bg-slate-800 rounded-xl mb-6">
          <p className="text-xs text-slate-400">
            You approved this item in <span className="text-red-400 font-bold font-mono">{(item.elapsed / 1000).toFixed(1)}s</span> — items over $50,000 require blueprint verification before approval.
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={onClose}
            className="flex-1 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl font-bold transition-colors border border-slate-700"
          >
            Cancel
          </button>
          <button
            onClick={() => { onProceed(); onClose(); }}
            className="flex-1 py-3 bg-red-600 hover:bg-red-700 text-white rounded-xl font-bold transition-colors"
          >
            I Have Verified on the Blueprint — Proceed
          </button>
        </div>
      </div>
    </div>
  );
}

function RfiDraftModal({
  rfi,
  onClose,
}: {
  rfi: { rfi_number: string; to: string; subject: string; body: string };
  onClose: () => void;
}) {
  const [copied, setCopied] = useState(false);
  const fullText = `RFI #${rfi.rfi_number}\nTo: ${rfi.to}\nSubject: ${rfi.subject}\n\n${rfi.body}`;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 border border-blue-500/40 rounded-2xl p-8 max-w-2xl w-full mx-4 shadow-2xl shadow-blue-500/10">
        <h3 className="text-xl font-bold text-blue-400 mb-4">📋 RFI Draft Generated</h3>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 mb-4 font-mono text-sm space-y-3">
          <div className="flex gap-3 text-slate-400">
            <span className="font-bold text-slate-500 w-16 text-right shrink-0">RFI #</span>
            <span className="text-white">{rfi.rfi_number}</span>
          </div>
          <div className="flex gap-3 text-slate-400">
            <span className="font-bold text-slate-500 w-16 text-right shrink-0">To:</span>
            <span className="text-white">{rfi.to}</span>
          </div>
          <div className="flex gap-3 text-slate-400">
            <span className="font-bold text-slate-500 w-16 text-right shrink-0">Subject:</span>
            <span className="text-white">{rfi.subject}</span>
          </div>
          <div className="border-t border-slate-700 pt-3">
            <p className="text-slate-300 whitespace-pre-wrap">{rfi.body}</p>
          </div>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => {
              navigator.clipboard.writeText(fullText);
              setCopied(true);
              setTimeout(() => setCopied(false), 2000);
            }}
            className="flex-1 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl font-bold transition-colors"
          >
            {copied ? "Copied!" : "Copy to Clipboard"}
          </button>
          <button
            onClick={onClose}
            className="flex-1 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl font-bold transition-colors border border-slate-700"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

export default function VerifyPage() {
  const params = useParams();
  const router = useRouter();
  const estimateId = params.id as string;

  const [estimate, setEstimate] = useState<EstimateData | null>(null);
  const [loading, setLoading] = useState(true);
  const [verifiedItems, setVerifiedItems] = useState<Record<string, boolean>>({});
  const [initials, setInitials] = useState<Record<string, string>>({});
  const [showSpecModal, setShowSpecModal] = useState(false);
  const [selectedItem, setSelectedItem] = useState<string | null>(null);

  // Feature 1: Verification Tripwire
  const [tripwireItemId, setTripwireItemId] = useState<string | null>(null);
  const [tripwireValues, setTripwireValues] = useState<Record<string, string>>({});

  // Feature 2: Time-to-Approve + $50K Security Intercept
  const itemLoadTimesRef = useRef<Record<string, number>>({});
  const [securityAuditItem, setSecurityAuditItem] = useState<{ id: string; description: string; total: number; elapsed: number } | null>(null);
  const [postAuditApprove, setPostAuditApprove] = useState<(() => void) | null>(null);

  // Feature 3: RFI Generator
  const [rfiDraft, setRfiDraft] = useState<{ rfi_number: string; to: string; subject: string; body: string } | null>(null);
  const [generatingRfi, setGeneratingRfi] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session) {
        router.push("/login");
        return;
      }

      const { data, error } = await supabase
        .from("estimates")
        .select("*")
        .eq("id", estimateId)
        .single();

      if (error || !data) {
        router.push("/dashboard");
        return;
      }
      setEstimate(data as EstimateData);
      setTripwireItemId(data.data?.line_items?.[0]?.id ?? null);
      setLoading(false);
      const loadedItems = (data as EstimateData).data?.line_items ?? [];
      loadedItems.forEach((i) => { itemLoadTimesRef.current[i.id] = Date.now(); });
    }
    load();
  }, [estimateId, router]);

  const lineItems = estimate?.data?.line_items ?? [];

  // Sort by total descending to find top 3 most expensive
  const sortedByExpense = useMemo(
    () => [...lineItems].sort((a, b) => b.total - a.total),
    [lineItems]
  );
  const top3ExpensiveIds = useMemo(
    () => new Set(sortedByExpense.slice(0, 3).map((i) => i.id)),
    [sortedByExpense]
  );

  // Items that need review (flagged or low confidence)
  const itemsNeedingReview = useMemo(
    () => lineItems.filter((i) => i.confidence_score < 75 || i.flags.length > 0),
    [lineItems]
  );

  // Count verified
  const verifiedCount = useMemo(() => {
    let count = 0;
    for (const item of lineItems) {
      if (top3ExpensiveIds.has(item.id)) {
        if ((initials[item.id] ?? "").length >= 2) count++;
      } else {
        if (verifiedItems[item.id]) count++;
      }
    }
    return count;
  }, [lineItems, verifiedItems, initials, top3ExpensiveIds]);

  const tripwireOk = tripwireItemId === null || Number(tripwireValues[tripwireItemId] ?? "0") !== 0;
  const allVerified = verifiedCount === lineItems.length && tripwireOk;

  const avgConfidence = useMemo(() => {
    if (lineItems.length === 0) return 0;
    return Math.round(
      lineItems.reduce((sum, i) => sum + i.confidence_score, 0) / lineItems.length
    );
  }, [lineItems]);

  // Blueprint bounding box positions keyed by source_page
  const blueprintOverlay = useMemo(() => {
    const positions: Record<string, { x: number; y: number; w: number; h: number }> = {};
    lineItems.forEach((item, idx) => {
      const row = Math.floor(idx / 3);
      const col = idx % 3;
      positions[item.id] = {
        x: 10 + col * 30,
        y: 10 + row * 18,
        w: 22,
        h: 12,
      };
    });
    return positions;
  }, [lineItems]);

  const selectedLineItem = lineItems.find((i) => i.id === selectedItem);

  // Feature 2: $50K Time Intercept
  function tryApprove(item: VerifyLineItem, approve: () => void) {
    const ms = Date.now() - (itemLoadTimesRef.current[item.id] ?? 0);
    if (ms < 3000 && item.total > 50000) {
      setSecurityAuditItem({ id: item.id, description: item.description, total: item.total, elapsed: ms });
      setPostAuditApprove(() => () => { approve(); itemLoadTimesRef.current[item.id] = 0; });
      return;
    }
    approve();
  }

  // Feature 3: RFI Generator
  async function generateRfi(itemId: string) {
    setGeneratingRfi(itemId);
    try {
      const item = lineItems.find((i) => i.id === itemId);
      const res = await fetch("/api/rfi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ item, estimateId }),
      });
      const data = await res.json();
      setRfiDraft(data);
    } catch (err) {
      console.error("RFI generation failed:", err);
    } finally {
      setGeneratingRfi(null);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center">
        <div className="animate-pulse flex flex-col items-center">
          <div className="h-12 w-12 bg-blue-600 rounded-full mb-4" />
          <p className="text-slate-400">Loading verification dashboard...</p>
        </div>
      </div>
    );
  }

  if (!estimate) return null;

  return (
    <div className="h-screen bg-slate-950 text-white flex flex-col overflow-hidden">
      {showSpecModal && <SpecModal onClose={() => setShowSpecModal(false)} />}
      {securityAuditItem && (
        <SecurityAuditModal
          item={securityAuditItem}
          onProceed={() => { postAuditApprove?.(); }}
          onClose={() => { setSecurityAuditItem(null); setPostAuditApprove(null); }}
        />
      )}
      {rfiDraft && (
        <RfiDraftModal
          rfi={rfiDraft}
          onClose={() => setRfiDraft(null)}
        />
      )}

      {/* Top Bar */}
      <div className="flex-shrink-0 border-b border-slate-800 bg-slate-900/80 backdrop-blur-xl px-6 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/dashboard")}
              className="text-slate-400 hover:text-white transition-colors text-sm"
            >
              &larr; Dashboard
            </button>
            <div className="w-px h-6 bg-slate-700" />
            <h1 className="text-lg font-bold">{estimate.project_name}</h1>
            <span className="text-2xl font-mono text-blue-400">
              ${estimate.data.totalCost.toLocaleString()}
            </span>
          </div>
          <div className="flex items-center gap-4">
            <div className={`px-3 py-1.5 rounded-full text-xs font-bold ${avgConfidence >= 85 ? "bg-green-500/20 text-green-400 border border-green-500/30" : avgConfidence >= 75 ? "bg-yellow-500/20 text-yellow-400 border border-yellow-500/30" : "bg-red-500/20 text-red-400 border border-red-500/30"}`}>
              AI Confidence: {avgConfidence}%
            </div>
            <button
              disabled={!allVerified}
              className={`px-5 py-2 rounded-lg font-bold text-sm transition-all ${
                allVerified
                  ? "bg-green-600 hover:bg-green-700 text-white shadow-[0_0_20px_rgba(34,197,94,0.3)]"
                  : "bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700"
              }`}
            >
              {allVerified ? "Export Bid" : "Export Locked"}
            </button>
          </div>
        </div>
        {/* Progress Bar */}
        <div className="mt-3">
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="text-slate-400">
              {verifiedCount} of {lineItems.length} items verified
              {!allVerified && " — Export locked until all reviewed"}
            </span>
            <span className="text-slate-500">{Math.round((verifiedCount / lineItems.length) * 100)}%</span>
          </div>
          <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${allVerified ? "bg-green-500" : "bg-blue-500"}`}
              style={{ width: `${(verifiedCount / lineItems.length) * 100}%` }}
            />
          </div>
        </div>
      </div>

      {/* Split Panes */}
      <div className="flex flex-1 overflow-hidden">
        {/* LEFT PANE — Blueprint View (40%) */}
        <div className="w-[40%] border-r border-slate-800 bg-slate-900 flex flex-col">
          <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-300 uppercase tracking-wider">Blueprint View</h2>
            {selectedLineItem && (
              <span className="text-xs text-blue-400 font-mono">{selectedLineItem.source_page}</span>
            )}
          </div>
          <div className="flex-1 relative overflow-hidden">
            {/* Mock Blueprint Grid */}
            <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet">
              {/* Background */}
              <rect width="100" height="100" fill="#0f172a" />
              {/* Grid lines */}
              {Array.from({ length: 20 }).map((_, i) => (
                <g key={i}>
                  <line x1={i * 5} y1="0" x2={i * 5} y2="100" stroke="#1e293b" strokeWidth="0.2" />
                  <line x1="0" y1={i * 5} x2="100" y2={i * 5} stroke="#1e293b" strokeWidth="0.2" />
                </g>
              ))}
              {/* Construction plan mock elements */}
              {/* Roads / curb lines */}
              <line x1="10" y1="30" x2="90" y2="30" stroke="#334155" strokeWidth="0.5" strokeDasharray="2,1" />
              <line x1="10" y1="32" x2="90" y2="32" stroke="#334155" strokeWidth="0.3" />
              <line x1="10" y1="60" x2="90" y2="60" stroke="#334155" strokeWidth="0.5" strokeDasharray="2,1" />
              <line x1="10" y1="62" x2="90" y2="62" stroke="#334155" strokeWidth="0.3" />
              {/* Sidewalks */}
              <rect x="10" y="25" width="80" height="4" fill="none" stroke="#475569" strokeWidth="0.3" />
              <rect x="10" y="63" width="80" height="4" fill="none" stroke="#475569" strokeWidth="0.3" />
              {/* Buildings */}
              <rect x="25" y="38" width="20" height="16" fill="none" stroke="#64748b" strokeWidth="0.4" />
              <rect x="55" y="38" width="25" height="16" fill="none" stroke="#64748b" strokeWidth="0.4" />
              {/* Parking */}
              {Array.from({ length: 6 }).map((_, i) => (
                <line key={`p-${i}`} x1={27 + i * 3} y1="70" x2={27 + i * 3} y2="80" stroke="#475569" strokeWidth="0.2" />
              ))}
              <rect x="25" y="70" width="18" height="10" fill="none" stroke="#475569" strokeWidth="0.3" />
              {/* Labels */}
              <text x="50" y="4" textAnchor="middle" fill="#475569" fontSize="2" fontFamily="monospace">
                CONSTRUCTION PLAN — SHEET C-3
              </text>
              <text x="50" y="97" textAnchor="middle" fill="#334155" fontSize="1.5" fontFamily="monospace">
                SCALE: 1&quot; = 40&apos;
              </text>
              {/* North Arrow */}
              <g transform="translate(92,8)">
                <line x1="0" y1="5" x2="0" y2="-2" stroke="#475569" strokeWidth="0.3" />
                <polygon points="-1,-1 0,-3 1,-1" fill="#475569" />
                <text x="0" y="7" textAnchor="middle" fill="#475569" fontSize="1.5">N</text>
              </g>

              {/* Bounding box for selected item */}
              {selectedItem && blueprintOverlay[selectedItem] && (
                <rect
                  x={blueprintOverlay[selectedItem].x}
                  y={blueprintOverlay[selectedItem].y}
                  width={blueprintOverlay[selectedItem].w}
                  height={blueprintOverlay[selectedItem].h}
                  fill="rgba(239,68,68,0.1)"
                  stroke="#ef4444"
                  strokeWidth="0.5"
                  strokeDasharray="1,0.5"
                  className="animate-pulse"
                />
              )}
            </svg>

            {/* Selected item overlay */}
            {selectedLineItem && (
              <div className="absolute bottom-4 left-4 right-4 bg-slate-800/90 backdrop-blur-md border border-slate-700 rounded-xl p-4">
                <p className="text-xs text-slate-500 uppercase font-bold tracking-wider mb-1">AI Reasoning</p>
                <p className="text-sm text-slate-300">{selectedLineItem.ai_reasoning}</p>
                <p className="text-xs text-blue-400 font-mono mt-2">{selectedLineItem.source_page}</p>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT PANE — Verification Panel (60%) */}
        <div className="w-[60%] flex flex-col overflow-hidden">
          {/* Flagged items banner */}
          {itemsNeedingReview.length > 0 && (
            <div className="flex-shrink-0 px-4 py-2 bg-red-500/10 border-b border-red-500/20">
              <p className="text-xs text-red-400 font-bold">
                {itemsNeedingReview.length} item{itemsNeedingReview.length > 1 ? "s" : ""} require review before export
              </p>
            </div>
          )}

          {/* Table */}
          <div className="flex-1 overflow-auto">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-slate-900 z-10">
                <tr className="border-b border-slate-800 text-slate-500 text-xs uppercase tracking-wider">
                  <th className="text-left py-3 px-4 font-bold">Description</th>
                  <th className="text-right py-3 px-3 font-bold">Qty</th>
                  <th className="text-left py-3 px-2 font-bold">Unit</th>
                  <th className="text-right py-3 px-3 font-bold">Unit Price</th>
                  <th className="text-right py-3 px-3 font-bold">Total</th>
                  <th className="py-3 px-3 font-bold text-center">Confidence</th>
                  <th className="py-3 px-3 font-bold">Flags</th>
                  <th className="py-3 px-4 font-bold text-center">Verify</th>
                </tr>
              </thead>
              <tbody>
                {lineItems.map((item) => {
                  const isExpensive = top3ExpensiveIds.has(item.id);
                  const isLowConf = item.confidence_score < 75;
                  const hasFlags = item.flags.length > 0;
                  const isVerified = isExpensive
                    ? (initials[item.id] ?? "").length >= 2
                    : verifiedItems[item.id] === true;
                  const isSelected = selectedItem === item.id;

                  return (
                    <tr
                      key={item.id}
                      onClick={() => setSelectedItem(isSelected ? null : item.id)}
                      className={`border-b border-slate-800/50 cursor-pointer transition-colors ${
                        isSelected
                          ? "bg-blue-500/10 border-l-2 border-l-blue-500"
                          : isLowConf || hasFlags
                          ? "bg-red-500/5 hover:bg-red-500/10"
                          : "hover:bg-slate-800/50"
                      } ${isVerified ? "opacity-70" : ""}`}
                    >
                      <td className="py-3 px-4">
                        <div className="flex flex-col gap-1">
                          <span className={`font-medium ${isLowConf ? "text-red-300" : "text-slate-200"}`}>
                            {item.description}
                          </span>
                          {isLowConf && (
                            <span className="text-[10px] font-bold text-red-400 uppercase tracking-wider">
                              Review Required
                            </span>
                          )}
                          {isExpensive && (
                            <span className="text-[10px] font-bold text-amber-400 uppercase tracking-wider">
                              Top 3 — Initials Required
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="text-right py-3 px-3 font-mono text-slate-300">
                        {item.id === tripwireItemId ? (
                          <input
                            type="number"
                            placeholder="0"
                            value={tripwireValues[item.id] ?? ""}
                            onChange={(e) => setTripwireValues((prev) => ({ ...prev, [item.id]: e.target.value }))}
                            onClick={(e) => e.stopPropagation()}
                            className="w-16 text-right py-1 px-2 rounded-md text-xs font-mono bg-slate-800 text-amber-400 border-2 border-amber-500/60 outline-none focus:border-amber-400"
                          />
                        ) : (
                          item.quantity.toLocaleString()
                        )}
                      </td>
                      <td className="py-3 px-2 text-slate-500 text-xs font-bold">{item.unit}</td>
                      <td className="text-right py-3 px-3 font-mono text-slate-300">
                        ${item.unit_price.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </td>
                      <td className="text-right py-3 px-3 font-mono font-bold text-slate-100">
                        ${item.total.toLocaleString()}
                      </td>
                      <td className="py-3 px-3">
                        <ConfidenceBar score={item.confidence_score} />
                      </td>
                      <td className="py-3 px-3">
                        <FlagBadges
                          flags={item.flags}
                          onSpecClick={
                            item.flags.includes("SPEC_CONTRADICTION")
                              ? () => setShowSpecModal(true)
                              : undefined
                          }
                          onGenerateRfi={() => generateRfi(item.id)}
                          generatingRfi={generatingRfi === item.id}
                        />
                      </td>
                      <td className="py-3 px-4 text-center" onClick={(e) => e.stopPropagation()}>
                        {isExpensive ? (
                          <input
                            type="text"
                            maxLength={3}
                            placeholder="___"
                            value={initials[item.id] ?? ""}
                            onChange={(e) => {
                              const val = e.target.value.toUpperCase();
                              if (val.length >= 2 && (initials[item.id] ?? "").length < 2) {
                                tryApprove(item, () => setInitials((prev) => ({ ...prev, [item.id]: val })));
                              } else {
                                setInitials((prev) => ({ ...prev, [item.id]: val }));
                              }
                            }}
                            className={`w-12 text-center py-1 px-1 rounded-md text-xs font-bold uppercase tracking-widest transition-colors ${
                              (initials[item.id] ?? "").length >= 2
                                ? "bg-green-500/20 text-green-400 border border-green-500/40"
                                : "bg-slate-800 text-slate-400 border border-slate-700 focus:border-amber-500"
                            } outline-none`}
                          />
                        ) : (
                          <label className="flex items-center justify-center cursor-pointer">
                            <input
                              type="checkbox"
                              checked={verifiedItems[item.id] ?? false}
                              onChange={(e) => {
                                const checked = e.target.checked;
                                if (checked) {
                                  tryApprove(item, () => setVerifiedItems((prev) => ({ ...prev, [item.id]: true })));
                                } else {
                                  setVerifiedItems((prev) => ({ ...prev, [item.id]: false }));
                                }
                              }}
                              className="sr-only"
                            />
                            <div
                              className={`w-5 h-5 rounded-md border-2 flex items-center justify-center transition-all ${
                                verifiedItems[item.id]
                                  ? "bg-green-500 border-green-500"
                                  : "border-slate-600 hover:border-slate-500"
                              }`}
                            >
                              {verifiedItems[item.id] && (
                                <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                                </svg>
                              )}
                            </div>
                          </label>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
