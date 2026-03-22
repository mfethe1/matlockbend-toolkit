"use client";

import { useState, useEffect } from "react";

type Customer = {
  id: string;
  name: string;
  company?: string;
  email?: string;
};

type Props = {
  estimateId: string;
  projectName: string;
};

export function SendToQuickBooks({ estimateId, projectName }: Props) {
  const [connected, setConnected] = useState<boolean | null>(null);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [selectedCustomer, setSelectedCustomer] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ success: boolean; message: string } | null>(null);
  const [showPanel, setShowPanel] = useState(false);

  useEffect(() => {
    fetch("/api/integrations/quickbooks")
      .then((r) => r.json())
      .then((d) => setConnected(d.connected))
      .catch(() => setConnected(false));
  }, []);

  const loadCustomers = async () => {
    try {
      const res = await fetch("/api/integrations/quickbooks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "list-customers" }),
      });
      const data = await res.json();
      if (data.success) setCustomers(data.customers);
    } catch {
      // silent — customers list is optional
    }
  };

  const handleOpen = () => {
    setShowPanel(true);
    loadCustomers();
    // Default due date: 30 days from now
    const due = new Date();
    due.setDate(due.getDate() + 30);
    setDueDate(due.toISOString().split("T")[0]);
  };

  const handleSend = async () => {
    if (!selectedCustomer) {
      setResult({ success: false, message: "Please select a customer." });
      return;
    }

    setBusy(true);
    setResult(null);
    try {
      const res = await fetch("/api/integrations/quickbooks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "create-invoice",
          estimateId,
          customerId: selectedCustomer,
          dueDate: dueDate || undefined,
          memo: `Estimate for ${projectName}`,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Failed to create invoice");
      setResult({
        success: true,
        message: `Invoice #${data.docNumber ?? data.invoiceId} created — $${data.total?.toLocaleString() ?? "N/A"}`,
      });
    } catch (error) {
      setResult({ success: false, message: (error as Error).message });
    } finally {
      setBusy(false);
    }
  };

  if (connected === null) return null;
  if (!connected) return null; // Don't show button if QBO not connected

  return (
    <>
      <button
        type="button"
        onClick={handleOpen}
        className="inline-flex items-center gap-2 rounded-md bg-green-600 px-3 py-2 text-sm font-medium text-white shadow-sm hover:bg-green-700"
      >
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
        </svg>
        Send to QuickBooks
      </button>

      {showPanel && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-2xl">
            <h3 className="mb-4 text-lg font-semibold text-gray-900">Create QuickBooks Invoice</h3>
            <p className="mb-4 text-sm text-gray-600">
              This will create an invoice in QuickBooks from your estimate: <strong>{projectName}</strong>
            </p>

            <div className="space-y-4">
              <div>
                <label htmlFor="qbo-customer" className="mb-1 block text-sm font-medium text-gray-700">
                  Customer
                </label>
                <select
                  id="qbo-customer"
                  value={selectedCustomer}
                  onChange={(e) => setSelectedCustomer(e.target.value)}
                  className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                >
                  <option value="">Select a customer...</option>
                  {customers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}{c.company ? ` (${c.company})` : ""}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="qbo-due" className="mb-1 block text-sm font-medium text-gray-700">
                  Due Date
                </label>
                <input
                  id="qbo-due"
                  type="date"
                  value={dueDate}
                  onChange={(e) => setDueDate(e.target.value)}
                  className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            {result && (
              <div className={`mt-4 rounded-lg p-3 text-sm ${result.success ? "bg-green-50 text-green-800" : "bg-red-50 text-red-800"}`}>
                {result.message}
              </div>
            )}

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => { setShowPanel(false); setResult(null); }}
                className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                {result?.success ? "Done" : "Cancel"}
              </button>
              {!result?.success && (
                <button
                  type="button"
                  onClick={handleSend}
                  disabled={busy || !selectedCustomer}
                  className="rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-green-700 disabled:opacity-50"
                >
                  {busy ? "Creating..." : "Create Invoice"}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
