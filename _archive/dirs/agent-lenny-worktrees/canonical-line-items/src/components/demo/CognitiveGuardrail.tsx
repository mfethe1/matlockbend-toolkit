// src/components/demo/CognitiveGuardrail.tsx

import { useState } from "react";
import type { LineItem } from "@/lib/demo/scenario-data";

export default function CognitiveGuardrail({ item }: { item: LineItem }) {
  const [initials, setInitials] = useState("");
  const [approved, setApproved] = useState(false);
  const isHighValue = item.total_cost > 50000;

  if (approved) return (
    <div className="flex items-center gap-2 px-3 py-1.5 bg-green-500/10 border border-green-500/20 rounded-lg text-green-400 text-xs font-bold uppercase">
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
      </svg>
      Verified by {initials}
    </div>
  );

  return (
    <div className="flex items-center gap-3">
      {isHighValue && (
        <span className="text-xs text-amber-500 font-bold uppercase tracking-wider animate-pulse">
          ⚠️ High Value Alert
        </span>
      )}
      <div className={`flex items-center gap-2 border rounded-lg p-1 pr-3 transition-colors ${
        initials.length >= 2 
          ? "border-blue-500/50 bg-blue-500/10" 
          : "border-slate-700 bg-slate-900"
      }`}>
        <input 
          type="text" 
          maxLength={3}
          value={initials}
          onChange={(e) => setInitials(e.target.value.toUpperCase())}
          placeholder="Initials"
          className="w-12 bg-transparent text-center font-mono font-bold text-white placeholder:text-slate-600 focus:outline-none uppercase"
        />
        <button 
          onClick={() => setApproved(true)}
          disabled={initials.length < 2}
          className="text-xs font-bold text-slate-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          Verify
        </button>
      </div>
    </div>
  );
}
