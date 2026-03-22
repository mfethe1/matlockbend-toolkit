import { NextRequest, NextResponse } from "next/server";

const EXCLUSIONARY_PATTERNS = [
  { pattern: "nic", label: "NIC (Not in Contract)" },
  { pattern: "not in contract", label: "Not in Contract" },
  { pattern: "by others", label: "By Others" },
  { pattern: "future phase", label: "Future Phase" },
  { pattern: "gc to provide", label: "GC to Provide" },
  { pattern: "owner supplied", label: "Owner Supplied" },
  { pattern: "bid alternate", label: "Bid Alternate" },
] as const;

type RiskLevel = "high" | "medium" | "low";

interface Finding {
  text: string;
  matched_pattern: string;
  risk_level: RiskLevel;
  recommendation: string;
}

function getRiskLevel(pattern: string): RiskLevel {
  switch (pattern) {
    case "nic":
    case "not in contract":
      return "high";
    case "by others":
    case "gc to provide":
    case "owner supplied":
      return "medium";
    default:
      return "low";
  }
}

function getRecommendation(pattern: string): string {
  switch (pattern) {
    case "nic":
    case "not in contract":
      return "Immediately verify scope assignment. This item may be excluded from all trade contracts, creating a coverage gap. Issue an RFI to confirm responsibility.";
    case "by others":
      return "Confirm which trade or party is responsible. \"By Others\" language often leads to scope gaps when no specific contractor is named. Request written clarification.";
    case "future phase":
      return "Verify phasing plan and confirm no interim provisions are required. Ensure current work does not conflict with future phase requirements.";
    case "gc to provide":
      return "Confirm this item is included in the GC's scope and budget. Coordinate procurement and delivery schedule with the project timeline.";
    case "owner supplied":
      return "Coordinate owner-furnished item delivery schedule. Confirm receiving, storage, and installation responsibilities are clearly assigned.";
    case "bid alternate":
      return "Verify whether the bid alternate has been accepted or rejected. If accepted, confirm the scope is included in the contract sum. If rejected, confirm the item is fully excluded.";
    default:
      return "Review flagged language and confirm scope assignment with the design team.";
  }
}

export async function POST(request: NextRequest) {
  try {
    const { text_blocks } = await request.json();

    if (!text_blocks || !Array.isArray(text_blocks) || text_blocks.length === 0) {
      return NextResponse.json(
        { error: "Missing or invalid text_blocks: expected a non-empty array of strings" },
        { status: 400 }
      );
    }

    const findings: Finding[] = [];

    for (const block of text_blocks) {
      if (typeof block !== "string") continue;

      const lowerBlock = block.toLowerCase();

      for (const { pattern, label } of EXCLUSIONARY_PATTERNS) {
        if (lowerBlock.includes(pattern)) {
          findings.push({
            text: block,
            matched_pattern: label,
            risk_level: getRiskLevel(pattern),
            recommendation: getRecommendation(pattern),
          });
        }
      }
    }

    const highRiskCount = findings.filter((f) => f.risk_level === "high").length;

    return NextResponse.json({
      scan_id: `NIC-SCAN-${Date.now().toString().slice(-8)}`,
      findings,
      total_blocks_scanned: text_blocks.length,
      high_risk_count: highRiskCount,
      scanned_at: new Date().toISOString(),
    });
  } catch (error) {
    console.error("[NIC Scanner]", error);
    return NextResponse.json(
      { error: "Failed to scan text blocks" },
      { status: 500 }
    );
  }
}
