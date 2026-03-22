/**
 * BuildBid Agent Memory — Continuous learning system
 * 
 * Patterns stolen from:
 * - OpenClaw: MEMORY.md rolling context, memory_search/memory_get
 * - mem0/Zep: Semantic memory with vector search
 * - MemGPT: Tiered memory (working → archival)
 * 
 * Three memory tiers:
 * 1. Session Memory — current conversation context (ephemeral)
 * 2. Project Memory — per-estimate learnings (persistent)
 * 3. Org Memory — company-wide pricing patterns (persistent, growing)
 */

import { adminDb } from "@/lib/db";

// ─── Types ──────────────────────────────────────────────────

export interface MemoryEntry {
  id?: string;
  orgId: string;
  projectId?: string;
  category: MemoryCategory;
  content: string;
  metadata: Record<string, unknown>;
  confidence: number; // 0-1, how reliable this memory is
  source: "agent" | "user" | "bid_result" | "market_data";
  createdAt: string;
  expiresAt?: string;
  usageCount: number;
}

export type MemoryCategory =
  | "pricing_pattern"      // "8in PVC sewer in OH typically $42-55/LF"
  | "vendor_preference"    // "Smith Concrete always 10% under market"
  | "scope_pattern"        // "Civil projects always need erosion control"
  | "bid_outcome"          // "Lost bid — we were 15% over on manholes"
  | "client_preference"    // "Acme Corp always wants detailed breakdowns"
  | "regional_adjustment"  // "Columbus OH labor runs 6% under national"
  | "lesson_learned"       // "Always add 5% contingency for soil conditions"
  | "document_pattern";    // "This client's blueprints always use metric"

// ─── Memory Store ───────────────────────────────────────────

export class AgentMemory {
  private orgId: string;

  constructor(orgId: string) {
    this.orgId = orgId;
  }

  /**
   * Store a new memory.
   */
  async store(entry: Omit<MemoryEntry, "id" | "orgId" | "createdAt" | "usageCount">): Promise<void> {
    const memory: MemoryEntry = {
      ...entry,
      orgId: this.orgId,
      createdAt: new Date().toISOString(),
      usageCount: 0,
    };

    if (adminDb) {
      try {
        await adminDb.from("agent_memories").insert(memory);
      } catch (err) {
        console.warn("[Memory] Failed to store:", err);
      }
    }
  }

  /**
   * Search memories by category and/or text.
   * In a production system, this would use pgvector for semantic search.
   */
  async search(
    query: string,
    opts?: {
      category?: MemoryCategory;
      projectId?: string;
      limit?: number;
      minConfidence?: number;
    }
  ): Promise<MemoryEntry[]> {
    if (!adminDb) return [];

    try {
      let q = adminDb
        .from("agent_memories")
        .select("*")
        .eq("orgId", this.orgId)
        .order("usageCount", { ascending: false })
        .limit(opts?.limit || 10);

      if (opts?.category) q = q.eq("category", opts.category);
      if (opts?.projectId) q = q.eq("projectId", opts.projectId);
      if (opts?.minConfidence) q = q.gte("confidence", opts.minConfidence);

      // Text search (basic ILIKE — replace with pgvector in production)
      if (query) q = q.ilike("content", `%${query}%`);

      const { data } = await q;
      return (data as MemoryEntry[]) || [];
    } catch {
      return [];
    }
  }

  /**
   * Record a bid outcome — the most valuable learning signal.
   * "We bid $1.8M on Creek Park sewer and won" or "Lost — we were 15% over"
   */
  async recordBidOutcome(
    estimateId: string,
    outcome: "won" | "lost" | "no_bid",
    details: {
      ourBid: number;
      winningBid?: number;
      notes?: string;
      lineItemFeedback?: Array<{
        description: string;
        ourPrice: number;
        actualPrice?: number;
        feedback: string;
      }>;
    }
  ): Promise<void> {
    // Store the outcome
    await this.store({
      projectId: estimateId,
      category: "bid_outcome",
      content: `Bid ${outcome}: Our bid $${details.ourBid.toLocaleString()}${
        details.winningBid
          ? `, winning bid $${details.winningBid.toLocaleString()} (${
              outcome === "lost"
                ? `we were ${Math.round(((details.ourBid - details.winningBid) / details.winningBid) * 100)}% over`
                : "we won"
            })`
          : ""
      }. ${details.notes || ""}`,
      metadata: details,
      confidence: 1.0, // Bid outcomes are ground truth
      source: "bid_result",
    });

    // Extract pricing patterns from line item feedback
    if (details.lineItemFeedback) {
      for (const item of details.lineItemFeedback) {
        if (item.actualPrice) {
          const pctDiff = Math.round(
            ((item.ourPrice - item.actualPrice) / item.actualPrice) * 100
          );
          await this.store({
            projectId: estimateId,
            category: "pricing_pattern",
            content: `${item.description}: We priced $${item.ourPrice.toLocaleString()}, actual was $${item.actualPrice.toLocaleString()} (${pctDiff > 0 ? "+" : ""}${pctDiff}%). ${item.feedback}`,
            metadata: { item: item.description, ourPrice: item.ourPrice, actualPrice: item.actualPrice, pctDiff },
            confidence: 0.95,
            source: "bid_result",
          });
        }
      }
    }
  }

  /**
   * Extract learnings from a completed estimate.
   * Called after an estimate is finalized.
   */
  async learnFromEstimate(estimate: {
    id: string;
    projectName: string;
    lineItems: Array<{ description: string; category: string; unitCost: number; unit: string; confidence: number }>;
    projectType?: string;
    location?: string;
  }): Promise<number> {
    let memoriesCreated = 0;

    // Group by category for pattern extraction
    const categoryPricing: Record<string, Array<{ desc: string; unitCost: number; unit: string }>> = {};
    for (const item of estimate.lineItems) {
      if (!categoryPricing[item.category]) categoryPricing[item.category] = [];
      categoryPricing[item.category].push({
        desc: item.description,
        unitCost: item.unitCost,
        unit: item.unit,
      });
    }

    // Store category-level pricing patterns
    for (const [category, items] of Object.entries(categoryPricing)) {
      const avgCost = items.reduce((s, i) => s + i.unitCost, 0) / items.length;
      const minCost = Math.min(...items.map((i) => i.unitCost));
      const maxCost = Math.max(...items.map((i) => i.unitCost));

      await this.store({
        projectId: estimate.id,
        category: "pricing_pattern",
        content: `${category} pricing for "${estimate.projectName}" (${estimate.projectType || "general"}${
          estimate.location ? `, ${estimate.location}` : ""
        }): avg $${avgCost.toFixed(2)}, range $${minCost.toFixed(2)}-$${maxCost.toFixed(2)}`,
        metadata: { category, avgCost, minCost, maxCost, itemCount: items.length },
        confidence: 0.8,
        source: "agent",
      });
      memoriesCreated++;
    }

    return memoriesCreated;
  }

  /**
   * Get relevant context for the agent's system prompt.
   * Called before each agent invocation to inject learned knowledge.
   */
  async getRelevantContext(
    query: string,
    estimateId?: string,
    limit: number = 5
  ): Promise<string> {
    const memories = await this.search(query, {
      limit,
      minConfidence: 0.7,
    });

    if (memories.length === 0) return "";

    const context = memories
      .map((m) => `[${m.category}] ${m.content}`)
      .join("\n");

    return `\nRELEVANT MEMORIES (from past bids and learnings):\n${context}\n`;
  }
}
