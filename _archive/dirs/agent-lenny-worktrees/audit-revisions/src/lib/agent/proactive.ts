/**
 * Proactive Agent — runs automatically, not on user request.
 *
 * Inspired by:
 * - OpenClaw's heartbeat system (periodic self-checks)
 * - Oh-My-OpenCode's Momus agent (plan reviewer for gaps)
 * - E2B's execution health checks
 *
 * This agent:
 * 1. Auto-validates every new estimate on creation
 * 2. Cross-checks pricing against learned data
 * 3. Generates warnings before the user even asks
 * 4. Suggests missing scope items based on project type
 *
 * Runs server-side — no user interaction needed.
 */

import { searchCostItems, applyRegionalAdjustment } from "../cost-database";
import { getLearnedUnitCost, getHistoricalBidRange } from "./learning";

export interface ValidationIssue {
  severity: "critical" | "warning" | "info";
  category: string;
  item?: string;
  message: string;
  suggestion?: string;
  /** Dollar impact if this issue isn't resolved */
  dollarImpact?: number;
}

export interface ProactiveReport {
  estimateId: string;
  timestamp: string;
  issues: ValidationIssue[];
  overallRisk: "high" | "medium" | "low";
  missingScope: string[];
  pricingFlags: string[];
  recommendation: string;
}

// ── Scope Checklists by Domain ─────────────────────────────────────────────

const CIVIL_REQUIRED_SCOPE = [
  { keyword: "mobilization", label: "Mobilization & Demobilization", typicalPct: 0.05 },
  { keyword: "erosion control", label: "Erosion Control / SWPPP", typicalPct: 0.02 },
  { keyword: "dewater", label: "Dewatering", typicalPct: 0.03 },
  { keyword: "maintenance of traffic|mot ", label: "Maintenance of Traffic (MOT)", typicalPct: 0.02 },
  { keyword: "bond|insurance", label: "Performance Bond & Insurance", typicalPct: 0.025 },
  { keyword: "as-built|asbuilt|record drawing", label: "As-Built Drawings", typicalPct: 0.005 },
  { keyword: "cctv|mandrel|air test", label: "Testing & Inspection (CCTV/Mandrel/Air)", typicalPct: 0.015 },
  { keyword: "contingency", label: "Contingency", typicalPct: 0.05 },
  { keyword: "survey|staking", label: "Surveying & Staking", typicalPct: 0.01 },
];

const RESIDENTIAL_REQUIRED_SCOPE = [
  { keyword: "permit", label: "Permits", typicalPct: 0.02 },
  { keyword: "dumpster|debris|cleanup", label: "Dumpster & Cleanup", typicalPct: 0.01 },
  { keyword: "superintendent|supervision", label: "Supervision", typicalPct: 0.04 },
  { keyword: "insurance|bond", label: "Insurance & Bonding", typicalPct: 0.015 },
  { keyword: "contingency", label: "Contingency", typicalPct: 0.05 },
];

const COMMERCIAL_REQUIRED_SCOPE = [
  ...CIVIL_REQUIRED_SCOPE,
  { keyword: "fire sprinkler|fire alarm", label: "Fire Protection", typicalPct: 0.04 },
  { keyword: "ada|accessible", label: "ADA Compliance", typicalPct: 0.01 },
  { keyword: "commissioning", label: "Commissioning", typicalPct: 0.01 },
];

// ── Main Validation ────────────────────────────────────────────────────────

export async function runProactiveValidation(
  estimateData: any,
  region: string = "National Average"
): Promise<ProactiveReport> {
  const issues: ValidationIssue[] = [];
  const missingScope: string[] = [];
  const pricingFlags: string[] = [];

  const lineItems = (estimateData.lineItems ?? []).filter((i: any) => !i.nicExcluded);
  const domain = estimateData.project_domain ?? "residential";
  const subtotal = estimateData.subtotal ?? 0;

  // ── 1. Scope Completeness Check ──────────────────────────────────────

  const scopeChecklist = domain === "civil" ? CIVIL_REQUIRED_SCOPE
    : domain === "commercial" ? COMMERCIAL_REQUIRED_SCOPE
    : RESIDENTIAL_REQUIRED_SCOPE;

  const allDescs = lineItems.map((i: any) => i.description?.toLowerCase() ?? "").join(" ");

  for (const required of scopeChecklist) {
    const patterns = required.keyword.split("|");
    const found = patterns.some(p => allDescs.includes(p));

    if (!found) {
      const estimatedCost = Math.round(subtotal * required.typicalPct);
      missingScope.push(required.label);
      issues.push({
        severity: estimatedCost > subtotal * 0.03 ? "critical" : "warning",
        category: "Missing Scope",
        message: `Missing: ${required.label} — typically ${(required.typicalPct * 100).toFixed(1)}% of project cost (~$${estimatedCost.toLocaleString()})`,
        suggestion: `Add a line item for ${required.label}`,
        dollarImpact: estimatedCost,
      });
    }
  }

  // ── 2. Pricing Anomaly Detection ─────────────────────────────────────

  for (const item of lineItems) {
    if (!item.unitCost || item.unitCost === 0) continue;

    // Check against cost DB
    const dbMatches = searchCostItems(item.description?.split(",")[0] ?? "");
    if (dbMatches.length > 0) {
      const marketCost = applyRegionalAdjustment(dbMatches[0].totalCost, region);
      const diff = ((item.unitCost - marketCost) / marketCost) * 100;

      if (Math.abs(diff) > 30) {
        pricingFlags.push(item.description);
        issues.push({
          severity: "critical",
          category: "Pricing Anomaly",
          item: item.description,
          message: `${item.description}: $${item.unitCost}/${item.unit} is ${Math.abs(Math.round(diff))}% ${diff > 0 ? "above" : "below"} market ($${marketCost}/${item.unit})`,
          suggestion: diff > 0
            ? "Verify this isn't overpriced — may lose the bid"
            : "Verify this isn't underpriced — may lose money on the job",
          dollarImpact: Math.abs(Math.round((item.unitCost - marketCost) * item.quantity)),
        });
      } else if (Math.abs(diff) > 15) {
        issues.push({
          severity: "warning",
          category: "Pricing Review",
          item: item.description,
          message: `${item.description}: $${item.unitCost}/${item.unit} is ${Math.abs(Math.round(diff))}% ${diff > 0 ? "above" : "below"} market ($${marketCost}/${item.unit})`,
        });
      }
    }

    // Check against learned data (user corrections)
    const learned = await getLearnedUnitCost(
      item.description ?? "",
      region,
      domain
    );
    if (learned && learned.sampleSize >= 2) {
      const learnedDiff = ((item.unitCost - learned.cost) / learned.cost) * 100;
      if (Math.abs(learnedDiff) > 20) {
        issues.push({
          severity: "warning",
          category: "Historical Mismatch",
          item: item.description,
          message: `${item.description}: $${item.unitCost} vs learned average $${learned.cost} (${learned.sampleSize} corrections, ${Math.round(learned.confidence * 100)}% confidence)`,
          suggestion: `Consider using $${learned.cost} based on past corrections`,
        });
      }
    }
  }

  // ── 3. Total Reasonableness Check ────────────────────────────────────

  const total = estimateData.total ?? estimateData.totalCost ?? 0;

  // Check against historical bids
  const historical = await getHistoricalBidRange(domain, region);
  if (historical && historical.count >= 3) {
    if (total > historical.maxTotal * 1.3) {
      issues.push({
        severity: "warning",
        category: "Total Review",
        message: `Total $${total.toLocaleString()} is 30%+ above historical max ($${historical.maxTotal.toLocaleString()}) for ${domain} projects in ${region}`,
        suggestion: `Historical win rate: ${historical.winRate}%. Average bid: $${historical.avgTotal.toLocaleString()}.`,
      });
    } else if (total < historical.minTotal * 0.7) {
      issues.push({
        severity: "critical",
        category: "Total Review",
        message: `Total $${total.toLocaleString()} is 30%+ below historical min ($${historical.minTotal.toLocaleString()}) — likely missing scope`,
      });
    }
  }

  // ── 4. Verification Items ────────────────────────────────────────────

  const verifyItems = lineItems.filter((i: any) => i.requiresVerification);
  if (verifyItems.length > 0) {
    issues.push({
      severity: "critical",
      category: "Requires Verification",
      message: `${verifyItems.length} line item(s) have $0 cost and require manual verification before bidding`,
      suggestion: "Click each flagged item to enter the verified cost from the plans",
    });
  }

  // ── 5. Low Confidence Items ──────────────────────────────────────────

  const lowConfItems = lineItems.filter((i: any) => (i.confidence ?? 1) < 0.6);
  if (lowConfItems.length > 0) {
    issues.push({
      severity: "warning",
      category: "Low Confidence",
      message: `${lowConfItems.length} line item(s) have confidence below 60% — quantities may be inaccurate`,
      suggestion: "Verify quantities against the plans before submission",
    });
  }

  // ── Build Report ─────────────────────────────────────────────────────

  const criticalCount = issues.filter(i => i.severity === "critical").length;
  const warningCount = issues.filter(i => i.severity === "warning").length;
  const totalDollarImpact = issues.reduce((s, i) => s + (i.dollarImpact ?? 0), 0);

  const overallRisk: "high" | "medium" | "low" =
    criticalCount > 0 ? "high" :
    warningCount > 3 ? "medium" : "low";

  const recommendation =
    overallRisk === "high"
      ? `⛔ DO NOT SUBMIT — ${criticalCount} critical issue(s) totaling ~$${totalDollarImpact.toLocaleString()} in potential exposure. Resolve before bidding.`
      : overallRisk === "medium"
      ? `⚠️ REVIEW RECOMMENDED — ${warningCount} items need attention. Estimate is directionally correct but needs refinement.`
      : `✅ READY FOR REVIEW — Estimate passes automated checks. Final human review recommended.`;

  return {
    estimateId: estimateData.id ?? "unknown",
    timestamp: new Date().toISOString(),
    issues,
    overallRisk,
    missingScope,
    pricingFlags,
    recommendation,
  };
}
