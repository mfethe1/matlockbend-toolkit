"use client";

import { useState, useEffect, useCallback } from "react";

type QBOStatus = {
  connected: boolean;
  company?: string;
  realmId?: string;
  error?: string;
};

export function QuickBooksIntegration() {
  const [status, setStatus] = useState<QBOStatus | null>(null);
  const [busy, setBusy] = useState<null | "connect" | "disconnect" | "import">(null);
  const [message, setMessage] = useState<string | null>(null);
  const [importCount, setImportCount] = useState<number | null>(null);

  const checkStatus = useCallback(async () => {
    try {
      const res = await fetch("/api/integrations/quickbooks");
      const data = await res.json();
      setStatus(data);
    } catch {
      setStatus({ connected: false, error: "Failed to check status" });
    }
  }, []);

  useEffect(() => {
    checkStatus();
  }, [checkStatus]);

  const handleConnect = () => {
    setBusy("connect");
    // Redirect to OAuth flow — the auth route handles the redirect to Intuit
    window.location.href = "/api/integrations/quickbooks/auth";
  };

  const handleDisconnect = async () => {
    setBusy("disconnect");
    setMessage(null);
    try {
      const res = await fetch("/api/integrations/quickbooks", { method: "DELETE" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Disconnect failed");
      setMessage("QuickBooks disconnected.");
      setStatus({ connected: false });
      setImportCount(null);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const handleImportItems = async () => {
    setBusy("import");
    setMessage(null);
    try {
      const res = await fetch("/api/integrations/quickbooks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "import-items" }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Import failed");
      setImportCount(data.imported);
      setMessage(`Imported ${data.imported} items from QuickBooks (${data.totalQBOItems} total in QBO).`);
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <article className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-green-100">
            <svg className="h-6 w-6 text-green-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
            </svg>
          </div>
          <div>
            <h3 className="text-lg font-semibold text-gray-900">QuickBooks Online</h3>
            <p className="text-sm text-gray-600">Invoicing, customer sync &amp; cost import</p>
          </div>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-medium ${
            status?.connected
              ? "bg-emerald-100 text-emerald-700"
              : "bg-gray-100 text-gray-600"
          }`}
        >
          {status === null ? "Checking..." : status.connected ? "Connected" : "Not connected"}
        </span>
      </div>

      {status?.connected && status.company && (
        <div className="mb-4 rounded-lg bg-gray-50 p-3">
          <dl className="space-y-1 text-sm">
            <div className="flex justify-between gap-2">
              <dt className="text-gray-500">Company</dt>
              <dd className="font-medium text-gray-800">{status.company}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-gray-500">Realm ID</dt>
              <dd className="font-mono text-xs text-gray-600">{status.realmId}</dd>
            </div>
            {importCount !== null && (
              <div className="flex justify-between gap-2">
                <dt className="text-gray-500">Items imported</dt>
                <dd className="text-gray-800">{importCount}</dd>
              </div>
            )}
          </dl>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        {!status?.connected ? (
          <button
            type="button"
            onClick={handleConnect}
            disabled={busy !== null}
            className="inline-flex items-center gap-2 rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-green-700 disabled:opacity-50"
          >
            {busy === "connect" ? (
              <>
                <Spinner /> Connecting...
              </>
            ) : (
              "Connect to QuickBooks"
            )}
          </button>
        ) : (
          <>
            <button
              type="button"
              onClick={handleImportItems}
              disabled={busy !== null}
              className="rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 disabled:opacity-50"
            >
              {busy === "import" ? "Importing..." : "Import Items"}
            </button>
            <button
              type="button"
              onClick={handleConnect}
              disabled={busy !== null}
              className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm font-medium text-gray-800 hover:bg-gray-50 disabled:opacity-50"
            >
              Reconnect
            </button>
            <button
              type="button"
              onClick={handleDisconnect}
              disabled={busy !== null}
              className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm font-medium text-red-700 hover:bg-red-100 disabled:opacity-50"
            >
              {busy === "disconnect" ? "Disconnecting..." : "Disconnect"}
            </button>
          </>
        )}
      </div>

      {message && (
        <p className={`mt-3 text-xs ${message.includes("fail") || message.includes("error") ? "text-red-600" : "text-gray-600"}`}>
          {message}
        </p>
      )}
    </article>
  );
}

function Spinner() {
  return (
    <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
  );
}
