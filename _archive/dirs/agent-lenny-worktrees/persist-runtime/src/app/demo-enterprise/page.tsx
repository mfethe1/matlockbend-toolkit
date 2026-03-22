"use client";

import { useState, useMemo, useRef } from "react";
import Link from "next/link";

interface DemoLineItem {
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

// Hardcoded Riverside Commons data — works even if DB is down
const DEMO_LINE_ITEMS: DemoLineItem[] = [
  {
    id: "d1",
    description: "Concrete Curb & Gutter - Type B",
    quantity: 4800,
    unit: "LF",
    unit_price: 18.5,
    total: 88800,
    confidence_score: 94,
    source_page: "Sheet C-3, Detail 4",
    ai_reasoning: "Measured curb line from civil plan C-3; matched spec section 32 11 23 for Type B profile.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d2",
    description: '4" Concrete Sidewalk (3000 PSI)',
    quantity: 12600,
    unit: "SF",
    unit_price: 6.25,
    total: 78750,
    confidence_score: 72,
    source_page: "Sheet C-4, Note 7",
    ai_reasoning: "Blueprint note C-4 specifies 3000 PSI but spec book section 32 13 13 calls for 4000 PSI — flagged for review.",
    flags: ["SPEC_CONTRADICTION"],
    status: "flagged",
    verified_by: null,
  },
  {
    id: "d3",
    description: '6" Concrete Driveway Aprons',
    quantity: 2400,
    unit: "SF",
    unit_price: 8.75,
    total: 21000,
    confidence_score: 91,
    source_page: "Sheet C-5, Detail 2",
    ai_reasoning: "Counted 8 driveway aprons at 300 SF each from site plan C-5.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d4",
    description: "Concrete Washout Area",
    quantity: 2,
    unit: "EA",
    unit_price: 1200,
    total: 2400,
    confidence_score: 88,
    source_page: "Sheet C-1, SWPPP Note 3",
    ai_reasoning: "SWPPP plan requires two concrete washout facilities per erosion control plan.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d5",
    description: "Reinforcing Steel #4 Bar (Curb)",
    quantity: 9600,
    unit: "LF",
    unit_price: 1.85,
    total: 17760,
    confidence_score: 86,
    source_page: "Sheet C-3, Detail 4",
    ai_reasoning: "2 bars continuous per curb detail, 4800 LF curb = 9600 LF rebar.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d6",
    description: "Sidewalk — North Perimeter (NIC?)",
    quantity: 3200,
    unit: "SF",
    unit_price: 6.25,
    total: 20000,
    confidence_score: 68,
    source_page: "Sheet C-4, Note 12",
    ai_reasoning: "Blueprint note 12 states 'Sidewalk by others' — this may be NIC (Not In Contract).",
    flags: ["NIC_RISK"],
    status: "flagged",
    verified_by: null,
  },
  {
    id: "d7",
    description: "Expansion Joint Material",
    quantity: 960,
    unit: "LF",
    unit_price: 3.5,
    total: 3360,
    confidence_score: 92,
    source_page: "Sheet C-3, Detail 5",
    ai_reasoning: "Expansion joints at 20' O.C. per detail, 4800 LF curb / 5 = 960 joints.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d8",
    description: "Form & Strip Curb (Labor)",
    quantity: 4800,
    unit: "LF",
    unit_price: 4.25,
    total: 20400,
    confidence_score: 95,
    source_page: "Sheet C-3",
    ai_reasoning: "Standard forming rate applied to 4800 LF curb installation.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d9",
    description: "Concrete Finishing (Broom Finish)",
    quantity: 18200,
    unit: "SF",
    unit_price: 0.85,
    total: 15470,
    confidence_score: 93,
    source_page: "Sheet C-4, Spec 32 13 13",
    ai_reasoning: "Total flatwork area (sidewalk + aprons) requiring broom finish per spec.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d10",
    description: "Mobilization & Layout",
    quantity: 1,
    unit: "LS",
    unit_price: 8500,
    total: 8500,
    confidence_score: 97,
    source_page: "General Conditions",
    ai_reasoning: "Standard mobilization allowance for concrete subcontractor scope.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d11",
    description: "Curing Compound Application",
    quantity: 18200,
    unit: "SF",
    unit_price: 0.35,
    total: 6370,
    confidence_score: 89,
    source_page: "Spec 32 13 13.3",
    ai_reasoning: "Spec requires Type 1-D curing compound on all exposed flatwork surfaces.",
    flags: [],
    status: "pending_review",
    verified_by: null,
  },
  {
    id: "d12",
    description: "ADA Detectable Warning Panels",
    quantity: 24,
    unit: "EA",
    unit_price: 72.5,
    total: 1740,
    confidence_score: 74,
    source_page: "Sheet C-6, Detail 8",
    ai_reasoning: "Counted ramp locations from C-6; Addendum 2 changed quantity from 18 to 24.",
    flags: ["ADDENDUM_CHANGED"],
    status: "flagged",
    verified_by: null,
  },
];

const DEMO_PROJECT_NAME = "Riverside Commons - Phase 1 (Concrete & Curb)";
const DEMO_TOTAL = 284550;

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

function FlagBadges({ flags, onSpecClick, onGenerateRfi, generating }: { flags: string[]; onSpecClick?: () => void; onGenerateRfi?: () => void; generating?: boolean }) {
  const showRfiButton = flags.includes("SPEC_CONTRADICTION") || flags.includes("NIC_RISK");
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
              <span key={flag} className="px-2 py-0.5 text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/30 rounded-full">
                NIC Risk
              </span>
            );
          case "ADDENDUM_CHANGED":
            return (
              <span key={flag} className="px-2 py-0.5 text-[10px] font-bold bg-blue-500/20 text-blue-400 border border-blue-500/30 rounded-full">
                Changed in Addendum 2
              </span>
            );
          case "LOW_CONFIDENCE":
            return (
              <span key={flag} className="px-2 py-0.5 text-[10px] font-bold bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 rounded-full">
                Low Confidence
              </span>
            );
          default:
            return null;
        }
      })}
      {showRfiButton && onGenerateRfi && (
        <button
          onClick={onGenerateRfi}
          disabled={generating}
          className="px-2 py-0.5 text-[10px] font-bold bg-purple-500/20 text-purple-400 border border-purple-500/30 rounded-full hover:bg-purple-500/30 transition-colors cursor-pointer disabled:opacity-50"
        >
          {generating ? "Generating..." : "Generate RFI →"}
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
        <p className="text-sm text-amber-400/90 font-mono mb-3">
          💰 Cost Impact: $6,300 difference on 12,600 SF (4000 PSI adds ~$0.50/SF over 3000 PSI)
        </p>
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

function SecurityAuditModal({ audit, onProceed, onClose }: { audit: { id: string; description: string; total: number; elapsed: number }; onProceed: () => void; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 border-2 border-red-500/40 rounded-2xl p-8 max-w-lg w-full mx-4 shadow-2xl">
        <h3 className="text-xl font-bold text-white mb-4">🔒 Security Audit Required</h3>
        <div className="space-y-3 mb-6">
          <div className="p-3 bg-slate-800 rounded-lg">
            <span className="text-xs text-slate-500 uppercase font-bold">Item</span>
            <p className="text-sm text-white font-medium">{audit.description}</p>
          </div>
          <div className="flex gap-3">
            <div className="flex-1 p-3 bg-slate-800 rounded-lg">
              <span className="text-xs text-slate-500 uppercase font-bold">Value</span>
              <p className="text-lg text-red-400 font-mono font-bold">${audit.total.toLocaleString()}</p>
            </div>
            <div className="flex-1 p-3 bg-slate-800 rounded-lg">
              <span className="text-xs text-slate-500 uppercase font-bold">Elapsed</span>
              <p className="text-lg text-amber-400 font-mono font-bold">{(audit.elapsed / 1000).toFixed(1)}s</p>
            </div>
          </div>
        </div>
        <p className="text-sm text-slate-400 mb-6">
          Please verify on plan sheet C-4 before proceeding.
        </p>
        <div className="flex gap-3">
          <button
            onClick={() => { onProceed(); onClose(); }}
            className="flex-1 py-3 bg-red-600 hover:bg-red-700 text-white rounded-xl font-bold transition-colors"
          >
            I Have Verified — Proceed
          </button>
          <button
            onClick={onClose}
            className="px-6 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl font-bold transition-colors"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}

function RfiDraftModal({ draft, onClose }: { draft: string; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl p-8 max-w-2xl w-full mx-4 shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-bold text-white">RFI Draft</h3>
          <div className="flex gap-2">
            <button
              onClick={() => { navigator.clipboard.writeText(draft); setCopied(true); setTimeout(() => setCopied(false), 2000); }}
              className="px-3 py-1.5 text-xs font-bold bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
            >
              {copied ? "Copied!" : "Copy to Clipboard"}
            </button>
            <button
              onClick={onClose}
              className="px-3 py-1.5 text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg transition-colors"
            >
              Close
            </button>
          </div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 font-mono text-sm text-slate-300 whitespace-pre-wrap max-h-[60vh] overflow-auto">
          {draft}
        </div>
      </div>
    </div>
  );
}

export default function DemoEnterprisePage() {
  const lineItems = DEMO_LINE_ITEMS;
  const [verifiedItems, setVerifiedItems] = useState<Record<string, boolean>>({});
  const [initials, setInitials] = useState<Record<string, string>>({});
  const [showSpecModal, setShowSpecModal] = useState(false);
  const [selectedItem, setSelectedItem] = useState<string | null>(null);

  // Feature 1: Tripwire — d4 qty blanked, user must fill non-zero
  const [tripwireValues, setTripwireValues] = useState<Record<string, string>>({});

  // Feature 2: $50K time intercept
  const itemLoadTimesRef = useRef<Record<string, number>>(
    Object.fromEntries(DEMO_LINE_ITEMS.map((i) => [i.id, Date.now()]))
  );
  const [securityAudit, setSecurityAudit] = useState<{ id: string; description: string; total: number; elapsed: number } | null>(null);
  const [pendingApprove, setPendingApprove] = useState<(() => void) | null>(null);

  // Feature 3: RFI generator
  const [rfiDraft, setRfiDraft] = useState<string | null>(null);
  const [generatingRfi, setGeneratingRfi] = useState<string | null>(null);

  const sortedByExpense = useMemo(
    () => [...lineItems].sort((a, b) => b.total - a.total),
    [lineItems]
  );
  const top3ExpensiveIds = useMemo(
    () => new Set(sortedByExpense.slice(0, 3).map((i) => i.id)),
    [sortedByExpense]
  );

  const itemsNeedingReview = useMemo(
    () => lineItems.filter((i) => i.confidence_score < 75 || i.flags.length > 0),
    [lineItems]
  );

  const verifiedCount = useMemo(() => {
    let count = 0;
    for (const item of lineItems) {
      if (top3ExpensiveIds.has(item.id)) {
        if ((initials[item.id] ?? "").length >= 2) count++;
      } else if (item.id === "d4") {
        const tv = tripwireValues["d4"] ?? "";
        if (verifiedItems[item.id] && tv !== "" && Number(tv) !== 0) count++;
      } else {
        if (verifiedItems[item.id]) count++;
      }
    }
    return count;
  }, [lineItems, verifiedItems, initials, top3ExpensiveIds, tripwireValues]);

  const allVerified = verifiedCount === lineItems.length;

  const avgConfidence = useMemo(() => {
    if (lineItems.length === 0) return 0;
    return Math.round(
      lineItems.reduce((sum, i) => sum + i.confidence_score, 0) / lineItems.length
    );
  }, [lineItems]);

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

  function tryApprove(item: DemoLineItem, approve: () => void) {
    const ms = Date.now() - (itemLoadTimesRef.current[item.id] ?? 0);
    if (ms < 3000 && item.total > 50000) {
      setSecurityAudit({ id: item.id, description: item.description, total: item.total, elapsed: ms });
      setPendingApprove(() => () => { approve(); itemLoadTimesRef.current[item.id] = 0; });
      return;
    }
    approve();
  }

  async function generateRfi(item: DemoLineItem) {
    setGeneratingRfi(item.id);
    try {
      const res = await fetch("/api/rfi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conflict_type: item.flags.find((f) => f === "SPEC_CONTRADICTION" || f === "NIC_RISK") ?? "UNKNOWN",
          item_description: item.description,
          blueprint_ref: item.source_page,
          spec_ref: item.ai_reasoning,
          project_name: DEMO_PROJECT_NAME,
        }),
      });
      const data = await res.json();
      setRfiDraft(data.rfi ?? data.draft ?? JSON.stringify(data, null, 2));
    } catch {
      setRfiDraft("Error generating RFI. Please try again.");
    } finally {
      setGeneratingRfi(null);
    }
  }

  const d4TripwireValid = (tripwireValues["d4"] ?? "") !== "" && Number(tripwireValues["d4"]) !== 0;

  const selectedLineItem = lineItems.find((i) => i.id === selectedItem);

  return (
    <div className="h-screen bg-slate-950 text-white flex flex-col overflow-hidden">
      {showSpecModal && <SpecModal onClose={() => setShowSpecModal(false)} />}
      {securityAudit && pendingApprove && (
        <SecurityAuditModal
          audit={securityAudit}
          onProceed={pendingApprove}
          onClose={() => { setSecurityAudit(null); setPendingApprove(null); }}
        />
      )}
      {rfiDraft && <RfiDraftModal draft={rfiDraft} onClose={() => setRfiDraft(null)} />}

      {/* Monday Demo Tip */}
      <div className="flex-shrink-0 mx-6 mt-3 mb-1 p-3 bg-blue-500/5 border border-blue-500/20 rounded-lg flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold text-blue-400 mb-1">Demo Strategy for Brad &amp; Matt</p>
          <p className="text-xs text-slate-400">1) Click the SPEC CONFLICT badge · 2) Click &quot;Generate RFI&quot; · 3) Try to approve Curb &amp; Gutter instantly (security intercept fires) · 4) Point to item d4 blank quantity</p>
        </div>
      </div>

      {/* Top Bar */}
      <div className="flex-shrink-0 border-b border-slate-800 bg-slate-900/80 backdrop-blur-xl px-6 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/" className="text-slate-400 hover:text-white transition-colors text-sm">
              &larr; Back
            </Link>
            <div className="w-px h-6 bg-slate-700" />
            <div className="flex items-center gap-2">
              <img src="/logo.jpg" alt="BuildBid" className="w-6 h-6 rounded" />
              <span className="text-sm font-bold text-slate-400">BuildBid</span>
            </div>
            <div className="w-px h-6 bg-slate-700" />
            <span className="px-2 py-0.5 text-[10px] font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30 rounded-full uppercase tracking-wider">
              Enterprise Demo
            </span>
            <h1 className="text-lg font-bold">{DEMO_PROJECT_NAME}</h1>
            <span className="text-2xl font-mono text-blue-400">
              ${DEMO_TOTAL.toLocaleString()}
            </span>
            <div className="flex gap-2 ml-2">
              <span className="px-2 py-1 bg-green-500/10 text-green-400 text-xs rounded border border-green-500/20 font-mono">Qty: 82%</span>
              <span className="px-2 py-1 bg-blue-500/10 text-blue-400 text-xs rounded border border-blue-500/20 font-mono">Price: 88%</span>
              <span className="px-2 py-1 bg-amber-500/10 text-amber-400 text-xs rounded border border-amber-500/20 font-mono">Scope: 75%</span>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className={`px-3 py-1.5 rounded-full text-xs font-bold ${avgConfidence >= 85 ? "bg-green-500/20 text-green-400 border border-green-500/30" : avgConfidence >= 75 ? "bg-yellow-500/20 text-yellow-400 border border-yellow-500/30" : "bg-red-500/20 text-red-400 border border-red-500/30"}`}>
              AI Confidence: {avgConfidence}%
            </div>
            <div className="flex flex-col items-end">
              <button
                disabled={!allVerified}
                className={`px-5 py-2 rounded-lg font-bold text-sm transition-all flex items-center ${
                  allVerified
                    ? "bg-green-600 hover:bg-green-700 text-white shadow-[0_0_20px_rgba(34,197,94,0.3)]"
                    : "bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700"
                }`}
              >
                {allVerified ? "Export Bid" : (
                  <>
                    <span className="relative flex h-2 w-2 mr-2">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500"></span>
                    </span>
                    Export Locked
                  </>
                )}
              </button>
              {!allVerified && (
                <span className="text-[10px] text-red-400/70 mt-1">3 unresolved flags must be cleared before export</span>
              )}
            </div>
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
            <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet">
              <rect width="100" height="100" fill="#0f172a" />
              {Array.from({ length: 20 }).map((_, i) => (
                <g key={i}>
                  <line x1={i * 5} y1="0" x2={i * 5} y2="100" stroke="#1e293b" strokeWidth="0.2" />
                  <line x1="0" y1={i * 5} x2="100" y2={i * 5} stroke="#1e293b" strokeWidth="0.2" />
                </g>
              ))}
              <line x1="10" y1="30" x2="90" y2="30" stroke="#334155" strokeWidth="0.5" strokeDasharray="2,1" />
              <line x1="10" y1="32" x2="90" y2="32" stroke="#334155" strokeWidth="0.3" />
              <line x1="10" y1="60" x2="90" y2="60" stroke="#334155" strokeWidth="0.5" strokeDasharray="2,1" />
              <line x1="10" y1="62" x2="90" y2="62" stroke="#334155" strokeWidth="0.3" />
              <rect x="10" y="25" width="80" height="4" fill="none" stroke="#475569" strokeWidth="0.3" />
              <rect x="10" y="63" width="80" height="4" fill="none" stroke="#475569" strokeWidth="0.3" />
              <rect x="25" y="38" width="20" height="16" fill="none" stroke="#64748b" strokeWidth="0.4" />
              <rect x="55" y="38" width="25" height="16" fill="none" stroke="#64748b" strokeWidth="0.4" />
              {Array.from({ length: 6 }).map((_, i) => (
                <line key={`p-${i}`} x1={27 + i * 3} y1="70" x2={27 + i * 3} y2="80" stroke="#475569" strokeWidth="0.2" />
              ))}
              <rect x="25" y="70" width="18" height="10" fill="none" stroke="#475569" strokeWidth="0.3" />
              <text x="50" y="4" textAnchor="middle" fill="#475569" fontSize="2" fontFamily="monospace">
                CONSTRUCTION PLAN — SHEET C-3
              </text>
              <text x="50" y="97" textAnchor="middle" fill="#334155" fontSize="1.5" fontFamily="monospace">
                SCALE: 1&quot; = 40&apos;
              </text>
              <g transform="translate(92,8)">
                <line x1="0" y1="5" x2="0" y2="-2" stroke="#475569" strokeWidth="0.3" />
                <polygon points="-1,-1 0,-3 1,-1" fill="#475569" />
                <text x="0" y="7" textAnchor="middle" fill="#475569" fontSize="1.5">N</text>
              </g>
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
          {itemsNeedingReview.length > 0 && (
            <div className="flex-shrink-0 px-4 py-2 bg-red-500/10 border-b border-red-500/20">
              <p className="text-xs text-red-400 font-bold">
                {itemsNeedingReview.length} item{itemsNeedingReview.length > 1 ? "s" : ""} require review before export
              </p>
            </div>
          )}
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
                        {item.id === "d4" ? (
                          <input
                            type="text"
                            placeholder="—"
                            value={tripwireValues["d4"] ?? ""}
                            onChange={(e) => setTripwireValues((prev) => ({ ...prev, d4: e.target.value.replace(/[^0-9]/g, "") }))}
                            onClick={(e) => e.stopPropagation()}
                            className="w-16 text-right py-1 px-2 rounded-md text-sm font-mono bg-slate-800 text-amber-400 border-2 border-amber-500/60 outline-none focus:border-amber-400 transition-colors"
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
                          onGenerateRfi={
                            (item.flags.includes("SPEC_CONTRADICTION") || item.flags.includes("NIC_RISK"))
                              ? () => generateRfi(item)
                              : undefined
                          }
                          generating={generatingRfi === item.id}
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
                              if (val.length >= 2) {
                                tryApprove(item, () => {
                                  setInitials((prev) => ({ ...prev, [item.id]: val }));
                                });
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
                          <label className={`flex items-center justify-center ${item.id === "d4" && !d4TripwireValid ? "opacity-40 cursor-not-allowed" : "cursor-pointer"}`}>
                            <input
                              type="checkbox"
                              checked={verifiedItems[item.id] ?? false}
                              disabled={item.id === "d4" && !d4TripwireValid}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  tryApprove(item, () => {
                                    setVerifiedItems((prev) => ({ ...prev, [item.id]: true }));
                                  });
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
