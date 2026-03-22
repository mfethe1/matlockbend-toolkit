/**
 * RFI Generator — POST /api/rfi/generate
 *
 * Accepts conflict data (spec mismatch, NIC risk, dimension ambiguity)
 * and generates a professional "Request for Information" email draft
 * addressed to the architect, asking for clarification before bid submission.
 *
 * Body:
 * {
 *   projectName: string,
 *   conflicts: Array<{
 *     type: "spec_mismatch" | "nic_risk" | "dimension_conflict" | "scope_gap",
 *     field: string,          // e.g. "Concrete PSI", "Sidewalk scope"
 *     docA: { name: string, value: string, page?: string },
 *     docB: { name: string, value: string, page?: string },
 *     costImpact?: number,
 *   }>,
 *   contractorName?: string,
 *   projectAddress?: string,
 *   bidDate?: string,
 * }
 *
 * Returns:
 * {
 *   subject: string,
 *   body: string,          // full email body (plain text, ready to send)
 *   rfiNumber: string,     // auto-generated RFI-YYYY-NNNN
 *   generatedAt: string,
 * }
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient as createServerSupabaseClient } from "@/utils/supabase/server";

// ─── RFI number generator ────────────────────────────────────────────────────

function generateRFINumber(): string {
  const year = new Date().getFullYear();
  const seq = Math.floor(Math.random() * 9000) + 1000;
  return `RFI-${year}-${seq}`;
}

// ─── LLM prompt ─────────────────────────────────────────────────────────────

function buildRFIPrompt(body: RFIRequestBody): string {
  const conflictLines = body.conflicts.map((c, i) => {
    const costNote = c.costImpact
      ? ` (cost impact: $${c.costImpact.toLocaleString()})`
      : "";
    switch (c.type) {
      case "spec_mismatch":
        return `${i + 1}. SPECIFICATION CONFLICT — ${c.field}${costNote}
   Drawing "${c.docA.name}"${c.docA.page ? ` (${c.docA.page})` : ""} states: ${c.docA.value}
   Specification "${c.docB.name}"${c.docB.page ? ` (${c.docB.page})` : ""} states: ${c.docB.value}
   Please clarify which governs.`;

      case "nic_risk":
        return `${i + 1}. SCOPE EXCLUSION (NIC) — ${c.field}${costNote}
   Document "${c.docA.name}" contains the note: "${c.docA.value}"
   Please confirm whether ${c.field} is included or excluded from this contract.
   If excluded, please identify the responsible party.`;

      case "dimension_conflict":
        return `${i + 1}. DIMENSION DISCREPANCY — ${c.field}${costNote}
   "${c.docA.name}"${c.docA.page ? ` (${c.docA.page})` : ""} shows: ${c.docA.value}
   "${c.docB.name}"${c.docB.page ? ` (${c.docB.page})` : ""} shows: ${c.docB.value}
   Please confirm the governing dimension.`;

      case "scope_gap":
        return `${i + 1}. SCOPE GAP — ${c.field}${costNote}
   The following scope item appears in one document but not the other: ${c.field}
   "${c.docA.name}" reference: ${c.docA.value}
   Please confirm if this is in scope.`;

      default:
        return `${i + 1}. CONFLICT — ${c.field}: ${c.docA.value} vs ${c.docB.value}`;
    }
  }).join("\n\n");

  const totalImpact = body.conflicts.reduce((sum, c) => sum + (c.costImpact || 0), 0);
  const impactNote = totalImpact > 0
    ? `\nTotal unresolved cost impact: $${totalImpact.toLocaleString()}`
    : "";

  return `You are a senior estimator at a construction firm preparing a formal Request for Information (RFI) to be sent to the project architect prior to bid submission.

Write a complete, professional RFI email based on the following conflicts detected in the project documents:

PROJECT: ${body.projectName}
${body.projectAddress ? `ADDRESS: ${body.projectAddress}` : ""}
${body.bidDate ? `BID DUE: ${body.bidDate}` : ""}
CONTRACTOR: ${body.contractorName || "BuildBid Estimating"}
RFI NUMBER: ${body.rfiNumber}${impactNote}

CONFLICTS REQUIRING CLARIFICATION:
${conflictLines}

Requirements for the email:
- Professional construction industry tone (formal but direct)
- Start with "Dear [Architect/EOR]," (use the placeholder)
- State that clarification is needed BEFORE bid submission to avoid scope disputes
- For spec conflicts: reference specific sections and drawings by name
- For NIC items: ask which party is responsible and request written confirmation
- End with a response deadline request (typically 3 business days before bid)
- Sign off with contractor name and estimator title
- Keep to 1–2 pages maximum (concise, no fluff)
- Include an RFI log header block at the top (project name, RFI number, date, subject)

Return ONLY the complete email text — no JSON, no code blocks, no preamble.`;
}

// ─── Types ───────────────────────────────────────────────────────────────────

interface RFIConflict {
  type: "spec_mismatch" | "nic_risk" | "dimension_conflict" | "scope_gap";
  field: string;
  docA: { name: string; value: string; page?: string };
  docB: { name: string; value: string; page?: string };
  costImpact?: number;
}

interface RFIRequestBody {
  projectName: string;
  conflicts: RFIConflict[];
  contractorName?: string;
  projectAddress?: string;
  bidDate?: string;
  rfiNumber?: string;
}

// ─── POST handler ─────────────────────────────────────────────────────────────

export async function POST(request: NextRequest) {
  const supabase = await createServerSupabaseClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const body = await request.json().catch(() => null) as RFIRequestBody | null;

  if (!body || !body.projectName || !body.conflicts || body.conflicts.length === 0) {
    return NextResponse.json(
      { error: "Missing required fields: projectName, conflicts[]" },
      { status: 400 }
    );
  }

  if (body.conflicts.length > 20) {
    return NextResponse.json({ error: "Maximum 20 conflicts per RFI" }, { status: 400 });
  }

  const rfiNumber = body.rfiNumber || generateRFINumber();
  const generatedAt = new Date().toISOString();

  const apiKey = process.env.ANTHROPIC_API_KEY;

  // If no API key, generate a well-structured fallback template
  if (!apiKey) {
    const fallback = generateFallbackRFI(body, rfiNumber, generatedAt);
    return NextResponse.json(fallback);
  }

  try {
    const prompt = buildRFIPrompt({ ...body, rfiNumber });

    const res = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
      },
      body: JSON.stringify({
        model: "claude-opus-4-6",  // Best quality for professional email generation
        max_tokens: 2048,
        messages: [{ role: "user", content: prompt }],
      }),
    });

    if (!res.ok) {
      console.error("[RFI] API error:", res.status);
      const fallback = generateFallbackRFI(body, rfiNumber, generatedAt);
      return NextResponse.json(fallback);
    }

    const data = await res.json();
    const emailBody = data.content?.[0]?.text?.trim() || "";

    if (!emailBody) {
      const fallback = generateFallbackRFI(body, rfiNumber, generatedAt);
      return NextResponse.json(fallback);
    }

    // Extract subject line from email body if present
    const subjectMatch = emailBody.match(/^(?:Subject|RE|SUBJECT)[:\s]+(.+?)(?:\n|$)/im);
    const subject = subjectMatch
      ? subjectMatch[1].trim()
      : `${rfiNumber}: Request for Information — ${body.projectName}`;

    return NextResponse.json({
      subject,
      body: emailBody,
      rfiNumber,
      generatedAt,
      conflictCount: body.conflicts.length,
      totalCostImpact: body.conflicts.reduce((s, c) => s + (c.costImpact || 0), 0),
    });
  } catch (err) {
    console.error("[RFI] Generation error:", err);
    const fallback = generateFallbackRFI(body, rfiNumber, generatedAt);
    return NextResponse.json(fallback);
  }
}

// ─── Fallback template (no API key) ──────────────────────────────────────────

function generateFallbackRFI(
  body: RFIRequestBody,
  rfiNumber: string,
  generatedAt: string
): object {
  const dateStr = new Date(generatedAt).toLocaleDateString("en-US", {
    year: "numeric", month: "long", day: "numeric",
  });

  const conflictItems = body.conflicts.map((c, i) =>
    `${i + 1}. [${c.type.replace(/_/g, " ").toUpperCase()}] ${c.field}
    ${c.docA.name}${c.docA.page ? ` (${c.docA.page})` : ""}: ${c.docA.value}
    ${c.docB.name}${c.docB.page ? ` (${c.docB.page})` : ""}: ${c.docB.value}
    ${c.costImpact ? `Cost Impact: $${c.costImpact.toLocaleString()}` : ""}`
  ).join("\n\n");

  const emailBody = `RFI No.: ${rfiNumber}
Date: ${dateStr}
Project: ${body.projectName}
${body.projectAddress ? `Address: ${body.projectAddress}\n` : ""}Subject: Request for Information — Pre-Bid Document Conflict Resolution

Dear [Architect / Engineer of Record],

We are preparing our bid for the above-referenced project and have identified the following conflicts and ambiguities in the project documents that require clarification prior to bid submission.

Without written resolution of these items, we cannot accurately scope or price the affected work, creating potential for post-award disputes.

ITEMS REQUIRING CLARIFICATION:

${conflictItems}

We respectfully request written responses to each item no later than three (3) business days prior to the bid due date${body.bidDate ? ` (${body.bidDate})` : ""}.

If the above items cannot be resolved prior to bid, we reserve the right to take exception or include an alternate unit price allowance.

Please do not hesitate to contact our office with any questions.

Respectfully,

${body.contractorName || "BuildBid Estimating"}
Lead Estimator

---
This RFI was auto-generated by BuildBid.app based on detected document conflicts.
RFI No. ${rfiNumber} | Generated: ${dateStr}`;

  return {
    subject: `${rfiNumber}: Request for Information — ${body.projectName}`,
    body: emailBody,
    rfiNumber,
    generatedAt,
    conflictCount: body.conflicts.length,
    totalCostImpact: body.conflicts.reduce((s, c) => s + (c.costImpact || 0), 0),
    fallback: true,
  };
}
