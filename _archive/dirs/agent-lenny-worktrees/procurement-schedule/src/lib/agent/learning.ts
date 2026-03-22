/**
 * Continuous Learning Engine — the "memory" that makes BuildBid get smarter.
 *
 * Inspired by:
 * - OpenClaw's memory system (MEMORY.md + memU pgvector)
 * - Oh-My-OpenCode's session continuity + notepad hooks
 * - E2B's execution traces for debugging
 *
 * Architecture:
 * 1. Every completed estimate becomes training data
 * 2. User edits teach us where the AI was wrong
 * 3. Bid outcomes (win/loss) calibrate our confidence scores
 * 4. Regional pricing drifts are tracked over time
 * 5. The agent can query its own history: "what did similar projects cost?"
 *
 * Storage: Supabase tables (cost_corrections, bid_outcomes, pricing_observations)
 * No filesystem, no vector DB dependency — keeps it deployable on Railway/Vercel.
 */

import { adminDb } from "@/lib/db";

// ── Types ──────────────────────────────────────────────────────────────────

export interface CostCorrection {
  originalDescription: string;
  originalUnitCost: number;
  correctedUnitCost: number;
  correctedBy: "user" | "agent" | "market_data";
  projectDomain: string;
  region: string;
  reason?: string;
  timestamp: string;
}

export interface BidOutcome {
  estimateId: string;
  projectDomain: string;
  totalBid: number;
  outcome: "won" | "lost" | "no_bid" | "pending";
  winningBid?: number;
  /** How far off were we? Positive = we were higher */
  deltaPercent?: number;
  region: string;
  timestamp: string;
}

export interface PricingObservation {
  costItemId: string;
  description: string;
  observedCost: number;
  source: "user_edit" | "market_api" | "bid_result" | "subcontractor_quote";
  region: string;
  projectDomain: string;
  timestamp: string;
}

// ── Capture Learning Signals ───────────────────────────────────────────────

/**
 * Record when a user edits a line item — this is the strongest learning signal.
 * If the user changes a $32/LF price to $55/LF, we learn our DB was wrong.
 */
export async function recordCostCorrection(
  correction: CostCorrection
): Promise<void> {
  try {
    await adminDb.from("cost_corrections").insert({
      original_description: correction.originalDescription,
      original_unit_cost: correction.originalUnitCost,
      corrected_unit_cost: correction.correctedUnitCost,
      corrected_by: correction.correctedBy,
      project_domain: correction.projectDomain,
      region: correction.region,
      reason: correction.reason,
      created_at: correction.timestamp,
    });
  } catch (err) {
    console.error("[Learning] Failed to record cost correction:", err);
  }
}

/**
 * Record a bid outcome — did we win or lose, and by how much?
 */
export async function recordBidOutcome(outcome: BidOutcome): Promise<void> {
  try {
    await adminDb.from("bid_outcomes").insert({
      estimate_id: outcome.estimateId,
      project_domain: outcome.projectDomain,
      total_bid: outcome.totalBid,
      outcome: outcome.outcome,
      winning_bid: outcome.winningBid,
      delta_percent: outcome.deltaPercent,
      region: outcome.region,
      created_at: outcome.timestamp,
    });
  } catch (err) {
    console.error("[Learning] Failed to record bid outcome:", err);
  }
}

/**
 * Record a pricing observation from any source.
 */
export async function recordPricingObservation(
  obs: PricingObservation
): Promise<void> {
  try {
    await adminDb.from("pricing_observations").insert({
      cost_item_id: obs.costItemId,
      description: obs.description,
      observed_cost: obs.observedCost,
      source: obs.source,
      region: obs.region,
      project_domain: obs.projectDomain,
      created_at: obs.timestamp,
    });
  } catch (err) {
    console.error("[Learning] Failed to record pricing observation:", err);
  }
}

// ── Query Learning Data ────────────────────────────────────────────────────

/**
 * Get the "learned" unit cost for an item based on correction history.
 * Returns the weighted average of recent corrections, or null if no data.
 *
 * This is the core of continuous learning: over time, the agent's prices
 * converge toward reality as users correct them.
 */
export async function getLearnedUnitCost(
  description: string,
  region: string,
  projectDomain: string
): Promise<{ cost: number; confidence: number; sampleSize: number } | null> {
  try {
    // Get recent corrections for similar items
    const { data: corrections } = await adminDb
      .from("cost_corrections")
      .select("corrected_unit_cost, created_at")
      .ilike("original_description", `%${description.slice(0, 30)}%`)
      .eq("region", region)
      .eq("project_domain", projectDomain)
      .order("created_at", { ascending: false })
      .limit(10);

    if (!corrections || corrections.length === 0) return null;

    // Time-weighted average (recent corrections count more)
    const now = Date.now();
    let weightedSum = 0;
    let totalWeight = 0;

    for (const c of corrections) {
      const ageMs = now - new Date(c.created_at).getTime();
      const ageDays = ageMs / (1000 * 60 * 60 * 24);
      // Exponential decay: half-life of 90 days
      const weight = Math.exp(-ageDays / 90);
      weightedSum += c.corrected_unit_cost * weight;
      totalWeight += weight;
    }

    const learnedCost = totalWeight > 0 ? weightedSum / totalWeight : corrections[0].corrected_unit_cost;

    // Confidence increases with sample size, maxes at 0.95
    const confidence = Math.min(0.95, 0.5 + corrections.length * 0.05);

    return {
      cost: Math.round(learnedCost * 100) / 100,
      confidence,
      sampleSize: corrections.length,
    };
  } catch {
    return null;
  }
}

/**
 * Get historical bid comparison data.
 * "What did similar projects in this region typically bid at?"
 */
export async function getHistoricalBidRange(
  projectDomain: string,
  region: string
): Promise<{ avgTotal: number; minTotal: number; maxTotal: number; winRate: number; count: number } | null> {
  try {
    const { data: outcomes } = await adminDb
      .from("bid_outcomes")
      .select("total_bid, outcome, winning_bid")
      .eq("project_domain", projectDomain)
      .eq("region", region)
      .order("created_at", { ascending: false })
      .limit(20);

    if (!outcomes || outcomes.length === 0) return null;

    const totals = outcomes.map((o: any) => o.total_bid);
    const wins = outcomes.filter((o: any) => o.outcome === "won").length;

    return {
      avgTotal: Math.round(totals.reduce((a: number, b: number) => a + b, 0) / totals.length),
      minTotal: Math.min(...totals),
      maxTotal: Math.max(...totals),
      winRate: totals.length > 0 ? Math.round((wins / totals.length) * 100) : 0,
      count: totals.length,
    };
  } catch {
    return null;
  }
}

// ── Auto-Detect Edits for Learning ─────────────────────────────────────────

/**
 * Compare two estimate snapshots and extract learning signals.
 * Called after every estimate save to capture user corrections.
 */
export async function getWinRateStats(
  projectDomain: string,
  region: string
): Promise<{ avgTotal: number; minTotal: number; maxTotal: number; winRate: number; count: number } | null> {
  return getHistoricalBidRange(projectDomain, region);
}

export function extractEditSignals(
  before: any,
  after: any,
  region: string,
  projectDomain: string
): CostCorrection[] {
  const corrections: CostCorrection[] = [];

  const beforeItems = new Map<string, any>();
  for (const item of before?.lineItems ?? []) {
    beforeItems.set(item.id, item);
  }

  for (const afterItem of after?.lineItems ?? []) {
    const beforeItem = beforeItems.get(afterItem.id);
    if (!beforeItem) continue;

    // Detect unit cost change
    if (
      beforeItem.unitCost !== afterItem.unitCost &&
      afterItem.edited === true &&
      Math.abs(beforeItem.unitCost - afterItem.unitCost) > 0.01
    ) {
      corrections.push({
        originalDescription: beforeItem.description,
        originalUnitCost: beforeItem.unitCost,
        correctedUnitCost: afterItem.unitCost,
        correctedBy: "user",
        projectDomain,
        region,
        reason: afterItem.sourceNote ?? "User edit",
        timestamp: new Date().toISOString(),
      });
    }
  }

  return corrections;
}
