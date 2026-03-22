"use client";

import { useState } from "react";

interface ShareButtonProps {
  estimateId: string;
}

export function ShareButton({ estimateId }: ShareButtonProps) {
  const [shareUrl, setShareUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleShare = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/share/${estimateId}`, { method: "POST" });
      if (!res.ok) throw new Error("Failed to generate share link");
      const data = await res.json();
      setShareUrl(data.shareUrl);
    } catch (err) {
      setError("Failed to generate share link");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = async () => {
    if (!shareUrl) return;
    await navigator.clipboard.writeText(shareUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (shareUrl) {
    return (
      <div className="flex items-center gap-2 bg-slate-800 rounded-lg p-2">
        <input
          readOnly
          value={shareUrl}
          className="flex-1 bg-transparent text-sm text-slate-200 px-2 outline-none min-w-0"
          onClick={(e) => (e.target as HTMLInputElement).select()}
        />
        <button
          onClick={handleCopy}
          className={`px-3 py-1.5 rounded text-sm font-medium transition-colors ${
            copied
              ? "bg-emerald-600 text-white"
              : "bg-blue-600 hover:bg-blue-500 text-white"
          }`}
        >
          {copied ? "✓ Copied" : "Copy"}
        </button>
      </div>
    );
  }

  return (
    <div>
      <button
        onClick={handleShare}
        disabled={loading}
        className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition-colors"
      >
        {loading ? (
          <span className="animate-spin">⏳</span>
        ) : (
          <span>🔗</span>
        )}
        {loading ? "Generating..." : "Share Estimate"}
      </button>
      {error && <p className="text-red-400 text-xs mt-1">{error}</p>}
    </div>
  );
}
