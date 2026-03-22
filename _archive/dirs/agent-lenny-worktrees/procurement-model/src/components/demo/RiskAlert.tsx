// src/components/demo/RiskAlert.tsx

export default function RiskAlert() {
  return (
    <div className="border border-red-500/20 bg-red-900/10 rounded-xl p-4 mb-6 animate-pulse">
      <div className="flex items-start gap-3">
        <div className="p-2 bg-red-500/10 rounded-full text-red-400">
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <div>
          <h3 className="text-red-400 font-bold mb-1">Conflict Detected: Spec Mismatch</h3>
          <p className="text-sm text-red-200/80 mb-3">
            Plan C-4 calls for <strong>3000 PSI</strong>, but Spec Book p.312 requires <strong>4000 PSI</strong>.
            <br/>
            Potential Cost Impact: <span className="text-red-300 font-mono">+$12,500.00</span>
          </p>
          <button className="px-3 py-1.5 bg-red-500/20 hover:bg-red-500/30 text-red-300 text-xs font-bold uppercase rounded border border-red-500/30 transition-colors">
            Draft RFI to Architect
          </button>
        </div>
      </div>
    </div>
  );
}
