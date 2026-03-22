"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

type InvitePayload = {
  id: string;
  estimateId: string;
  divisionCode: string;
  divisionName: string;
  tradeLabel: string;
  scopedSnapshot: {
    projectName: string;
    lineItems: Array<{ id: string; description: string; quantity: number; unit: string; totalCost: number }>;
    subtotal: number;
  };
};

function fmt(value: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value);
}

export default function ITBSubmissionPage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";
  const [invite, setInvite] = useState<InvitePayload | null>(null);
  const [quotedAmount, setQuotedAmount] = useState<string>("");
  const [leadTimeDays, setLeadTimeDays] = useState<string>("");
  const [notes, setNotes] = useState("");
  const [bidderName, setBidderName] = useState("");
  const [bidderEmail, setBidderEmail] = useState("");
  const [status, setStatus] = useState<string>("loading");

  useEffect(() => {
    fetch(`/api/itb/invites/${token}`)
      .then((r) => r.json())
      .then((data) => {
        if (data.error) {
          setStatus(data.error);
          return;
        }
        setInvite(data.invite);
        setStatus("ready");
      })
      .catch(() => setStatus("Failed to load invite"));
  }, [token]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setStatus("submitting");

    const response = await fetch("/api/itb/submissions", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        inviteToken: token,
        quotedAmount: Number(quotedAmount),
        leadTimeDays: leadTimeDays ? Number(leadTimeDays) : undefined,
        notes,
        bidderName,
        bidderEmail,
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      setStatus(data.error || "Submit failed");
      return;
    }

    setStatus("submitted");
  }

  if (status === "loading") return <div className="p-8">Loading ITB…</div>;
  if (!invite) return <div className="p-8 text-red-600">{status}</div>;

  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <h1 className="text-2xl font-bold text-gray-900">{invite.tradeLabel} ITB</h1>
      <p className="text-sm text-gray-600 mt-1">{invite.scopedSnapshot.projectName} · Division {invite.divisionCode} {invite.divisionName}</p>

      <div className="mt-6 rounded-lg border border-gray-200 bg-white p-4">
        <h2 className="font-semibold text-gray-900">Scope (trade-scoped)</h2>
        <p className="text-sm text-gray-600 mb-3">Only line items for this division are visible.</p>
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {invite.scopedSnapshot.lineItems.map((item) => (
            <div key={item.id} className="flex justify-between text-sm border-b border-gray-100 pb-1">
              <span>{item.description}</span>
              <span>{item.quantity} {item.unit}</span>
            </div>
          ))}
        </div>
        <p className="mt-3 text-sm font-medium">Package subtotal: {fmt(invite.scopedSnapshot.subtotal)}</p>
      </div>

      <form onSubmit={onSubmit} className="mt-6 rounded-lg border border-gray-200 bg-white p-4 space-y-3">
        <h2 className="font-semibold text-gray-900">Submit bid</h2>
        <input className="w-full rounded border p-2" placeholder="Company / bidder name" value={bidderName} onChange={(e) => setBidderName(e.target.value)} />
        <input className="w-full rounded border p-2" placeholder="Bidder email" type="email" value={bidderEmail} onChange={(e) => setBidderEmail(e.target.value)} />
        <input className="w-full rounded border p-2" placeholder="Quoted amount (USD)" type="number" required value={quotedAmount} onChange={(e) => setQuotedAmount(e.target.value)} />
        <input className="w-full rounded border p-2" placeholder="Lead time (days)" type="number" value={leadTimeDays} onChange={(e) => setLeadTimeDays(e.target.value)} />
        <textarea className="w-full rounded border p-2" placeholder="Notes / exclusions" value={notes} onChange={(e) => setNotes(e.target.value)} rows={4} />
        <button className="rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700" type="submit">Submit bid</button>
        {status === "submitted" && <p className="text-green-700 text-sm">Bid submitted. Thank you.</p>}
        {status !== "ready" && status !== "submitted" && status !== "submitting" && <p className="text-red-600 text-sm">{status}</p>}
      </form>
    </div>
  );
}
