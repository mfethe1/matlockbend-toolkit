import { adminDb } from "@/lib/db";
import { reviewEstimate } from "@/lib/estimate-reviewer";
import { runProactiveValidation } from "@/lib/agent/proactive";
import { runAgent } from "@/lib/agent/core";
import { getWinRateStats } from "@/lib/agent/learning";

export type CouncilSource = "rules" | "proactive" | "ai" | "historical";

export interface CouncilFinding {
  source: CouncilSource;
  severity: "critical" | "warning" | "info";
  code: string;
  message: string;
}

export interface ReviewCouncilReport {
  estimateId: string;
  createdAt: string;
  readinessScore: number;
  recommendation: "APPROVE" | "REVISE" | "REJECT";
  findings: CouncilFinding[];
  actionItems: string[];
  sourceScores: Record<CouncilSource, number>;
}

const WEIGHTS: Record<CouncilSource, number> = {
  rules: 0.3,
  proactive: 0.35,
  ai: 0.2,
  historical: 0.15,
};

function scoreFromFindings(findings: CouncilFinding[]): number {
  const critical = findings.filter((f) => f.severity === "critical").length;
  const warning = findings.filter((f) => f.severity === "warning").length;
  return Math.max(0, 100 - critical * 30 - warning * 10);
}

function dedupeFindings(findings: CouncilFinding[]): CouncilFinding[] {
  const seen = new Map<string, CouncilFinding>();
  for (const finding of findings) {
    const key = `${finding.severity}|${finding.message.trim().toLowerCase()}`;
    if (!seen.has(key)) seen.set(key, finding);
  }
  return Array.from(seen.values());
}

function toRecommendation(score: number, findings: CouncilFinding[]): "APPROVE" | "REVISE" | "REJECT" {
  const criticalCount = findings.filter((f) => f.severity === "critical").length;
  if (criticalCount > 0 || score < 60) return "REJECT";
  if (score < 80 || findings.some((f) => f.severity === "warning")) return "REVISE";
  return "APPROVE";
}

function buildActionItems(findings: CouncilFinding[]): string[] {
  const items = findings
    .filter((f) => f.severity !== "info")
    .map((f) => f.message.replace(/^\W+/, ""));
  return Array.from(new Set(items)).slice(0, 12);
}

async function loadEstimate(estimateId: string) {
  if (!adminDb) throw new Error("Database not configured");

  const { data, error } = await adminDb
    .from("estimates")
    .select("id, user_id, project_name, data")
    .eq("id", estimateId)
    .single();

  if (error || !data) throw new Error("Estimate not found");

  const estimateData = data.data || {};
  estimateData.id = data.id;
  estimateData.projectName = estimateData.projectName || data.project_name || "Untitled";
  estimateData.total = estimateData.total ?? estimateData.totalCost ?? 0;
  estimateData.lineItems = estimateData.lineItems || [];
  estimateData.rooms = estimateData.rooms || [];

  return {
    userId: data.user_id || "system",
    estimate: estimateData,
  };
}

export async function runReviewCouncil(estimateId: string): Promise<ReviewCouncilReport> {
  const { estimate, userId } = await loadEstimate(estimateId);

  const ruleReviewPromise = Promise.resolve(reviewEstimate(estimate, estimate.location || "National Average"));
  const proactivePromise = runProactiveValidation(estimate, estimate.location || "National Average");
  const aiPromise = runAgent(
    "Review and critique this estimate. Do not edit any line items. Return only: top risks, scope gaps, and pricing concerns.",
    [],
    { estimateId, userId, data: estimate, dirty: false }
  );
  const historicalPromise = getWinRateStats(
    estimate.project_domain || "residential",
    estimate.location || "National Average"
  );

  const [ruleResult, proactiveResult, aiResult, historicalResult] = await Promise.allSettled([
    ruleReviewPromise,
    proactivePromise,
    aiPromise,
    historicalPromise,
  ]);

  const ruleReview = ruleResult.status === "fulfilled"
    ? ruleResult.value
    : { approved: false, score: 50, findings: [], summary: "Rule review unavailable" };

  const proactiveReport = proactiveResult.status === "fulfilled"
    ? proactiveResult.value
    : { issues: [], estimateId, timestamp: new Date().toISOString(), overallRisk: "medium" as const, missingScope: [], pricingFlags: [], recommendation: "Proactive validation unavailable" };

  const aiReview = aiResult.status === "fulfilled"
    ? aiResult.value
    : { reply: "AI reviewer unavailable for this run.", toolCalls: [], updatedEstimate: null, dirty: false };

  const winRate = historicalResult.status === "fulfilled" ? historicalResult.value : null;

  const findings: CouncilFinding[] = [];

  for (const f of ruleReview.findings) {
    findings.push({ source: "rules", severity: f.severity, code: f.code, message: f.message });
  }

  for (const issue of proactiveReport.issues) {
    findings.push({
      source: "proactive",
      severity: issue.severity,
      code: `PROACTIVE_${issue.category.toUpperCase().replace(/\W+/g, "_")}`,
      message: issue.message,
    });
  }

  if (aiReview.reply?.trim()) {
    const lines = aiReview.reply
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean)
      .slice(0, 12);
    for (const line of lines) {
      findings.push({
        source: "ai",
        severity: /critical|blocker|high risk|missing|zero|underpriced|overpriced/i.test(line) ? "warning" : "info",
        code: "AI_REVIEW",
        message: line,
      });
    }
  }

  if (winRate) {
    const belowMin = estimate.total < winRate.minTotal * 0.7;
    const aboveMax = estimate.total > winRate.maxTotal * 1.3;
    if (belowMin || aboveMax) {
      findings.push({
        source: "historical",
        severity: belowMin ? "critical" : "warning",
        code: "HISTORICAL_OUTLIER",
        message: `Total $${Math.round(estimate.total).toLocaleString()} is outside historical band (${Math.round(winRate.minTotal).toLocaleString()} - ${Math.round(winRate.maxTotal).toLocaleString()}) with ${winRate.winRate}% win rate.`,
      });
    } else {
      findings.push({
        source: "historical",
        severity: "info",
        code: "HISTORICAL_IN_BAND",
        message: `Total aligns with historical band. Win rate baseline: ${winRate.winRate}% across ${winRate.count} bids.`,
      });
    }
  }

  const dedupedFindings = dedupeFindings(findings);

  const sourceScores: Record<CouncilSource, number> = {
    rules: ruleReview.score,
    proactive: scoreFromFindings(
      dedupedFindings.filter((f) => f.source === "proactive")
    ),
    ai: scoreFromFindings(dedupedFindings.filter((f) => f.source === "ai")),
    historical: scoreFromFindings(
      dedupedFindings.filter((f) => f.source === "historical")
    ),
  };

  const readinessScore = Math.round(
    sourceScores.rules * WEIGHTS.rules +
      sourceScores.proactive * WEIGHTS.proactive +
      sourceScores.ai * WEIGHTS.ai +
      sourceScores.historical * WEIGHTS.historical
  );

  const recommendation = toRecommendation(readinessScore, dedupedFindings);

  const report: ReviewCouncilReport = {
    estimateId,
    createdAt: new Date().toISOString(),
    readinessScore,
    recommendation,
    findings: dedupedFindings,
    actionItems: buildActionItems(dedupedFindings),
    sourceScores,
  };

  return report;
}

export async function persistCouncilReport(report: ReviewCouncilReport): Promise<void> {
  if (!adminDb) return;

  try {
    await adminDb.from("review_council_reports").insert({
      estimate_id: report.estimateId,
      report,
      recommendation: report.recommendation,
      readiness_score: report.readinessScore,
      created_at: report.createdAt,
    });
  } catch (err) {
    console.warn("[ReviewCouncil] review_council_reports insert failed (best-effort):", err);
  }

  try {
    const { data: estimateRow } = await adminDb
      .from("estimates")
      .select("data")
      .eq("id", report.estimateId)
      .single();

    const currentData = estimateRow?.data || {};
    await adminDb
      .from("estimates")
      .update({
        data: {
          ...currentData,
          reviewCouncilLatest: report,
        },
        updated_at: new Date().toISOString(),
      })
      .eq("id", report.estimateId);
  } catch (err) {
    console.warn("[ReviewCouncil] estimate latest-report update failed (best-effort):", err);
  }
}
