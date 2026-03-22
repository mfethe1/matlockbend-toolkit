/**
 * Proposal Engine - Generates professional construction bid documents
 */

import type { Estimate, LineItem } from "@/types/estimate";

export interface Proposal {
  estimateId: string;
  projectName: string;
  date: string;
  total: number;
  subtotal: number;
  markup: number;
  introduction: string;
  lineItems: LineItem[];
  qualifications: string[];
  exclusions: string[];
  terms: string[];
}

export function generateProposal(estimate: Estimate): Proposal {
  return {
    estimateId: estimate.id,
    projectName: estimate.projectName,
    date: new Date().toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
    }),
    total: estimate.total,
    subtotal: estimate.subtotal,
    markup: estimate.markup,
    introduction: `We are pleased to submit our proposal for the ${estimate.projectName} project. Based on our analysis of the provided project documents and current regional market rates, we have prepared a comprehensive estimate covering the specified scope of work.`,
    lineItems: estimate.lineItems,
    qualifications: [
      "All work to be performed during standard business hours (7 AM - 4 PM).",
      "Pricing based on current material market rates; valid for 30 days.",
      "Assumes standard site access for equipment and personnel.",
      "Project cleanup and final disposal of debris included in General Conditions.",
      "Mobilization and insurance included in overhead costs.",
    ],
    exclusions: [
      "Permits, fees, and bonds (unless specifically listed as a line item).",
      "Hazardous material abatement or removal.",
      "Unforeseen subsurface conditions or rock excavation.",
      "Overtime work or accelerated schedule premiums.",
      "Utilities connection fees and municipal charges.",
    ],
    terms: [
      "Payment terms: Net 30 from date of invoice.",
      "Progress billing will be submitted every 15 days.",
      "Change orders must be approved in writing before work begins.",
      "Warranties: 1-year standard workmanship warranty included.",
    ],
  };
}

export function formatProposalAsHtml(proposal: Proposal): string {
  const lineItemsHtml = proposal.lineItems
    .map(
      (item) => `
    <tr style="border-bottom: 1px solid #eee;">
      <td style="padding: 12px; text-align: left;">${item.description}</td>
      <td style="padding: 12px; text-align: right;">${item.quantity}</td>
      <td style="padding: 12px; text-align: left;">${item.unit}</td>
      <td style="padding: 12px; text-align: right;">$${item.unitCost.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
      <td style="padding: 12px; text-align: right; font-weight: bold;">$${item.totalCost.toLocaleString()}</td>
    </tr>
  `
    )
    .join("");

  return `
    <div style="font-family: 'Helvetica', 'Arial', sans-serif; max-width: 800px; margin: 0 auto; color: #333; padding: 40px; border: 1px solid #eee;">
      <div style="display: flex; justify-between; align-items: start; margin-bottom: 40px;">
        <div style="flex: 1;">
          <h1 style="margin: 0; color: #1a365d; font-size: 28px;">BUILD<span style="color: #2563eb;">BID</span> PROPOSAL</h1>
          <p style="color: #64748b; margin-top: 5px;">Enterprise Construction Estimation</p>
        </div>
        <div style="text-align: right;">
          <p style="margin: 0; font-weight: bold;">Date: ${proposal.date}</p>
          <p style="margin: 0; color: #64748b;">Ref: ${proposal.estimateId.slice(0, 8)}</p>
        </div>
      </div>

      <div style="margin-bottom: 30px;">
        <h2 style="font-size: 18px; border-bottom: 2px solid #2563eb; padding-bottom: 8px;">PROJECT: ${proposal.projectName}</h2>
        <p style="line-height: 1.6;">${proposal.introduction}</p>
      </div>

      <h3 style="font-size: 16px; text-transform: uppercase; color: #64748b; margin-bottom: 15px;">Scope of Work & Pricing</h3>
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 30px;">
        <thead>
          <tr style="background: #f8fafc; color: #64748b; font-size: 12px; text-transform: uppercase;">
            <th style="padding: 12px; text-align: left;">Description</th>
            <th style="padding: 12px; text-align: right;">Qty</th>
            <th style="padding: 12px; text-align: left;">Unit</th>
            <th style="padding: 12px; text-align: right;">Rate</th>
            <th style="padding: 12px; text-align: right;">Total</th>
          </tr>
        </thead>
        <tbody>
          ${lineItemsHtml}
        </tbody>
      </table>

      <div style="display: flex; justify-content: flex-end; margin-bottom: 40px;">
        <div style="width: 300px; background: #f8fafc; padding: 20px; border-radius: 8px;">
          <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
            <span>Subtotal:</span>
            <span>$${proposal.subtotal.toLocaleString()}</span>
          </div>
          <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
            <span>Markup (${proposal.markup}%):</span>
            <span>$${((proposal.subtotal * proposal.markup) / 100).toLocaleString()}</span>
          </div>
          <div style="display: flex; justify-content: space-between; border-top: 1px solid #cbd5e1; padding-top: 10px; font-weight: bold; font-size: 20px; color: #2563eb;">
            <span>Total Bid:</span>
            <span>$${proposal.total.toLocaleString()}</span>
          </div>
        </div>
      </div>

      <div style="grid-template-columns: 1fr 1fr; display: grid; gap: 40px; margin-bottom: 40px;">
        <div>
          <h3 style="font-size: 14px; text-transform: uppercase; color: #1a365d;">Qualifications</h3>
          <ul style="font-size: 13px; line-height: 1.6; padding-left: 20px;">
            ${proposal.qualifications.map((q) => `<li>${q}</li>`).join("")}
          </ul>
        </div>
        <div>
          <h3 style="font-size: 14px; text-transform: uppercase; color: #1a365d;">Exclusions</h3>
          <ul style="font-size: 13px; line-height: 1.6; padding-left: 20px;">
            ${proposal.exclusions.map((e) => `<li>${e}</li>`).join("")}
          </ul>
        </div>
      </div>

      <div style="margin-top: 60px; border-top: 1px solid #eee; padding-top: 40px;">
        <h3 style="font-size: 14px; text-transform: uppercase; color: #1a365d; margin-bottom: 20px;">Acceptance of Proposal</h3>
        <div style="display: flex; gap: 40px;">
          <div style="flex: 1; border-bottom: 1px solid #333; height: 40px;"></div>
          <div style="flex: 1; border-bottom: 1px solid #333; height: 40px;"></div>
        </div>
        <div style="display: flex; gap: 40px; font-size: 12px; color: #64748b; margin-top: 8px;">
          <div style="flex: 1;">Signature</div>
          <div style="flex: 1;">Date</div>
        </div>
      </div>
    </div>
  `;
}
