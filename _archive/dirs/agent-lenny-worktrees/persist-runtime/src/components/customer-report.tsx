"use client";

import { useMemo } from "react";
import type { LineItem, NICExclusion } from "@/types/estimate";

interface CustomerReportProps {
  projectName: string;
  estimateId: string;
  createdAt: string;
  lineItems: LineItem[];
  total: number;
  lowRange?: number;
  highRange?: number;
  confidence: number;
  nicExclusions?: NICExclusion[];
  companyName?: string;
  companyLogo?: string;
  companyAddress?: string;
  companyPhone?: string;
  companyEmail?: string;
  validDays?: number;
  notes?: string;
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

export function CustomerReport({
  projectName,
  estimateId,
  createdAt,
  lineItems,
  total,
  lowRange,
  highRange,
  confidence,
  nicExclusions,
  companyName = "Your Company",
  companyAddress,
  companyPhone,
  companyEmail,
  validDays = 30,
  notes,
}: CustomerReportProps) {
  // Group by category — customer sees simplified view (no unit costs, no confidence)
  const grouped = useMemo(() => {
    const map = new Map<string, { items: { description: string; quantity: number; unit: string; totalCost: number }[]; subtotal: number }>();
    for (const item of lineItems) {
      if (item.nicExcluded) continue; // Don't show NIC-excluded items
      const cat = item.category || "General";
      if (!map.has(cat)) map.set(cat, { items: [], subtotal: 0 });
      const group = map.get(cat)!;
      group.items.push({
        description: item.description,
        quantity: item.quantity,
        unit: item.unit,
        totalCost: item.totalCost,
      });
      group.subtotal += item.totalCost;
    }
    return Array.from(map.entries()).sort((a, b) => b[1].subtotal - a[1].subtotal);
  }, [lineItems]);

  const expiryDate = new Date(createdAt);
  expiryDate.setDate(expiryDate.getDate() + validDays);

  return (
    <div className="bg-white text-gray-900 min-h-screen print:min-h-0" id="customer-report">
      {/* Print-optimized styles */}
      <style>{`
        @media print {
          body { background: white !important; }
          #customer-report { font-size: 11pt; }
          .no-print { display: none !important; }
          .page-break { page-break-before: always; }
          @page { margin: 0.75in; }
        }
      `}</style>

      {/* Cover Header */}
      <header className="border-b-2 border-blue-600 pb-6 mb-8">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">{companyName}</h1>
            {companyAddress && <p className="text-sm text-gray-500 mt-1">{companyAddress}</p>}
            <div className="flex gap-4 text-sm text-gray-500 mt-1">
              {companyPhone && <span>📞 {companyPhone}</span>}
              {companyEmail && <span>✉️ {companyEmail}</span>}
            </div>
          </div>
          <div className="text-right">
            <p className="text-xs text-gray-400 uppercase tracking-wide">Proposal #</p>
            <p className="text-lg font-mono font-semibold text-gray-700">{estimateId.slice(0, 8).toUpperCase()}</p>
            <p className="text-sm text-gray-500 mt-1">{formatDate(createdAt)}</p>
          </div>
        </div>
      </header>

      {/* Project Title */}
      <section className="mb-8">
        <p className="text-sm text-gray-400 uppercase tracking-wider font-semibold">Construction Proposal</p>
        <h2 className="text-2xl font-bold text-gray-900 mt-1">{projectName}</h2>
      </section>

      {/* Total — Big and clean for the customer */}
      <section className="bg-blue-50 border border-blue-200 rounded-xl p-6 mb-8">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-semibold text-blue-700 uppercase tracking-wide">Proposed Price</p>
            <p className="text-4xl font-bold text-blue-900 mt-1">{formatCurrency(total)}</p>
            {lowRange && highRange && lowRange > 0 && highRange > 0 && (
              <p className="text-sm text-blue-600 mt-1">
                Estimated range: {formatCurrency(lowRange)} – {formatCurrency(highRange)}
              </p>
            )}
          </div>
          <div className="text-right">
            <p className="text-xs text-gray-500">Valid through</p>
            <p className="text-sm font-semibold text-gray-700">{formatDate(expiryDate.toISOString())}</p>
            <p className="text-xs text-gray-400 mt-1">{validDays} days from proposal date</p>
          </div>
        </div>
      </section>

      {/* Scope Summary — Category level only (no unit costs) */}
      <section className="mb-8">
        <h3 className="text-lg font-bold text-gray-900 mb-4 border-b border-gray-200 pb-2">
          Scope of Work
        </h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200">
              <th className="text-left py-2 font-semibold text-gray-600">Category</th>
              <th className="text-right py-2 font-semibold text-gray-600">Items</th>
              <th className="text-right py-2 font-semibold text-gray-600">Amount</th>
            </tr>
          </thead>
          <tbody>
            {grouped.map(([category, { items, subtotal }]) => (
              <tr key={category} className="border-b border-gray-100">
                <td className="py-2.5 text-gray-800 font-medium">{category}</td>
                <td className="py-2.5 text-right text-gray-500">{items.length}</td>
                <td className="py-2.5 text-right font-semibold text-gray-900 tabular-nums">
                  {formatCurrency(subtotal)}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t-2 border-gray-300">
              <td className="py-3 font-bold text-gray-900">Total</td>
              <td className="py-3 text-right text-gray-500">
                {lineItems.filter(i => !i.nicExcluded).length}
              </td>
              <td className="py-3 text-right text-xl font-bold text-blue-700 tabular-nums">
                {formatCurrency(total)}
              </td>
            </tr>
          </tfoot>
        </table>
      </section>

      {/* Detailed line items — customer sees quantities and totals, NOT unit costs or confidence */}
      <section className="mb-8 page-break">
        <h3 className="text-lg font-bold text-gray-900 mb-4 border-b border-gray-200 pb-2">
          Detailed Breakdown
        </h3>
        {grouped.map(([category, { items }]) => (
          <div key={category} className="mb-6">
            <h4 className="text-sm font-bold text-gray-700 uppercase tracking-wide mb-2 bg-gray-50 px-3 py-1.5 rounded">
              {category}
            </h4>
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs text-gray-500 uppercase tracking-wider">
                  <th className="text-left py-1.5 px-2">Description</th>
                  <th className="text-right py-1.5 px-2">Qty</th>
                  <th className="text-center py-1.5 px-2">Unit</th>
                  <th className="text-right py-1.5 px-2">Amount</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item, idx) => (
                  <tr key={idx} className="border-b border-gray-50">
                    <td className="py-1.5 px-2 text-gray-700">{item.description}</td>
                    <td className="py-1.5 px-2 text-right text-gray-600 tabular-nums">{item.quantity.toLocaleString()}</td>
                    <td className="py-1.5 px-2 text-center text-gray-400">{item.unit}</td>
                    <td className="py-1.5 px-2 text-right font-medium text-gray-900 tabular-nums">
                      {formatCurrency(item.totalCost)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </section>

      {/* NIC Exclusions */}
      {nicExclusions && nicExclusions.length > 0 && (
        <section className="mb-8">
          <h3 className="text-lg font-bold text-gray-900 mb-4 border-b border-gray-200 pb-2">
            Exclusions & Clarifications
          </h3>
          <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
            <p className="text-sm font-semibold text-amber-800 mb-2">
              The following items are NOT included in this proposal:
            </p>
            <ul className="space-y-1.5">
              {nicExclusions.map((exc, idx) => (
                <li key={idx} className="flex items-start gap-2 text-sm text-amber-900">
                  <span className="mt-0.5">•</span>
                  <span>
                    <strong>{exc.item}</strong>
                    {exc.note && <span className="text-amber-700"> — {exc.note}</span>}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      {/* Notes / Terms */}
      <section className="mb-8">
        <h3 className="text-lg font-bold text-gray-900 mb-4 border-b border-gray-200 pb-2">
          Terms & Conditions
        </h3>
        <div className="text-sm text-gray-600 space-y-2">
          {notes && <p>{notes}</p>}
          <p>• This proposal is valid for <strong>{validDays} days</strong> from the date issued.</p>
          <p>• Pricing is based on current material and labor costs and may be subject to adjustment if acceptance is delayed.</p>
          <p>• Any work not specifically described in the scope above is excluded from this proposal.</p>
          <p>• Payment terms: Net 30 days from date of invoice unless otherwise agreed in writing.</p>
          <p>• Change orders will be priced and approved in writing before work proceeds.</p>
        </div>
      </section>

      {/* Signature Block */}
      <section className="mt-12 grid grid-cols-2 gap-12">
        <div>
          <p className="text-sm font-semibold text-gray-700 mb-8">Accepted By (Customer):</p>
          <div className="border-b border-gray-400 mb-2" />
          <p className="text-xs text-gray-500">Signature & Date</p>
          <div className="border-b border-gray-400 mt-6 mb-2" />
          <p className="text-xs text-gray-500">Printed Name & Title</p>
        </div>
        <div>
          <p className="text-sm font-semibold text-gray-700 mb-8">Submitted By ({companyName}):</p>
          <div className="border-b border-gray-400 mb-2" />
          <p className="text-xs text-gray-500">Signature & Date</p>
          <div className="border-b border-gray-400 mt-6 mb-2" />
          <p className="text-xs text-gray-500">Printed Name & Title</p>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-12 pt-4 border-t border-gray-200 text-center">
        <p className="text-xs text-gray-400">
          Generated by BuildBid · AI-Powered Construction Estimation · buildbid.app
        </p>
      </footer>

      {/* Print Button */}
      <div className="no-print fixed bottom-6 right-6 flex gap-3">
        <button
          onClick={() => window.print()}
          className="px-6 py-3 bg-blue-600 text-white rounded-xl font-semibold shadow-lg hover:bg-blue-700 transition-all"
        >
          🖨️ Print / Save PDF
        </button>
      </div>
    </div>
  );
}
