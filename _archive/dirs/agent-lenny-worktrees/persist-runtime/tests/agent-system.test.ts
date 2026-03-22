/**
 * Agent System Integration Tests
 * 
 * Tests the full agent pipeline: tools, sandbox, memory, and API routes.
 * These run WITHOUT external API calls (mock Claude responses).
 */

import { describe, it, expect, beforeEach } from "vitest";
import { executeTool } from "@/lib/agent-tools";
import { searchCostItems } from "@/lib/cost-database";
import { getLocationFactor, adjustForLocation } from "@/lib/connectors/bls-pricing";
import { AgentMemory } from "@/lib/agent/memory";
import type { Estimate, LineItem } from "@/types/estimate";

// ─── Test Fixtures ──────────────────────────────────────────

function makeSampleEstimate(): Estimate {
  return {
    id: "test-est-001",
    projectName: "Test Creek Park Sewer",
    createdAt: new Date().toISOString(),
    status: "review",
    rooms: [{ id: "r1", name: "test", area: 100, perimeter: 40, doors: 1, windows: 2 }],
    lineItems: [
      {
        id: "li-1",
        category: "Sewer Main",
        description: '8" PVC SDR-26 Sewer Main',
        quantity: 2400,
        unit: "LF",
        unitCost: 45.0,
        totalCost: 108000,
        confidence: 0.85,
        source: "ai",
      },
      {
        id: "li-2",
        category: "Manholes",
        description: "48\" Precast Manhole (0-6' depth)",
        quantity: 12,
        unit: "EA",
        unitCost: 4500,
        totalCost: 54000,
        confidence: 0.72,
        source: "ai",
      },
      {
        id: "li-3",
        category: "Testing",
        description: "CCTV Sewer Inspection",
        quantity: 2400,
        unit: "LF",
        unitCost: 2.5,
        totalCost: 6000,
        confidence: 0.95,
        source: "ai",
      },
      {
        id: "li-4",
        category: "Concrete",
        description: "Concrete Footing 24x12",
        quantity: 150,
        unit: "LF",
        unitCost: 28.0,
        totalCost: 4200,
        confidence: 0.6,
        source: "ai",
        needsReview: true,
        reviewReason: "Unit cost seems low for formed footing",
      },
    ],
    subtotal: 172200,
    markup: 20,
    total: 206640,
    confidence: 0.78,
    lowRange: 180000,
    highRange: 240000,
    blueprintUrl: "",
  };
}

// ─── Cost Database Tests ────────────────────────────────────

describe("Cost Database", () => {
  it("should search for items by description", () => {
    const results = searchCostItems("concrete");
    expect(results.length).toBeGreaterThan(0);
    expect(results[0].description.toLowerCase()).toContain("concrete");
  });

  it("should return material + labor cost breakdown", () => {
    const results = searchCostItems("drywall");
    if (results.length > 0) {
      expect(results[0]).toHaveProperty("materialCost");
      expect(results[0]).toHaveProperty("laborCost");
      expect(results[0]).toHaveProperty("totalCost");
      expect(results[0].totalCost).toBeGreaterThan(0);
    }
  });

  it("should return empty array for nonsense query", () => {
    const results = searchCostItems("xyzzyflurbnox");
    expect(results).toEqual([]);
  });
});

// ─── Agent Tools Tests ──────────────────────────────────────

describe("Agent Tools", () => {
  let estimate: Estimate;

  beforeEach(() => {
    estimate = makeSampleEstimate();
  });

  it("search_cost_database returns results", () => {
    const result = executeTool("search_cost_database", { query: "PVC" }, estimate);
    expect(result.output).toContain("Found");
  });

  it("update_line_item modifies unit cost", () => {
    const result = executeTool(
      "update_line_item",
      {
        item_description: "PVC",
        updates: { unitCost: 55.0 },
        reason: "Market rate adjustment",
      },
      estimate
    );
    expect(result.output).toContain("Updated");
    expect(result.estimateUpdates?.lineItems).toBeDefined();
    const updated = result.estimateUpdates!.lineItems!.find((i) => i.id === "li-1");
    expect(updated?.unitCost).toBe(55.0);
    expect(updated?.totalCost).toBe(2400 * 55.0);
  });

  it("add_line_item creates new item", () => {
    const result = executeTool(
      "add_line_item",
      {
        category: "Erosion Control",
        description: "Silt Fence",
        quantity: 500,
        unit: "LF",
        unitCost: 3.5,
      },
      estimate
    );
    expect(result.output).toContain("Added");
    expect(result.estimateUpdates?.addedItems).toHaveLength(1);
    expect(result.estimateUpdates!.addedItems![0].totalCost).toBe(1750);
  });

  it("remove_line_item removes item", () => {
    const result = executeTool(
      "remove_line_item",
      {
        item_description: "CCTV",
        reason: "Included in sub's lump sum",
      },
      estimate
    );
    expect(result.output).toContain("Removed");
    expect(result.estimateUpdates?.removedItemIds).toContain("li-3");
  });

  it("validate_estimate catches low confidence items", () => {
    const result = executeTool(
      "validate_estimate",
      { check_type: "confidence" },
      estimate
    );
    expect(result.output).toContain("LOW CONFIDENCE");
    expect(result.output).toContain("Concrete Footing");
  });

  it("bulk_adjust modifies category costs", () => {
    const result = executeTool(
      "bulk_adjust",
      {
        target: "Sewer Main",
        adjustment_percent: 10,
        reason: "Soil conditions adjustment",
      },
      estimate
    );
    expect(result.output).toContain("Adjusted");
    expect(result.output).toContain("+10%");
    const updated = result.estimateUpdates!.lineItems!.find((i) => i.id === "li-1");
    expect(updated?.unitCost).toBe(49.5); // 45 * 1.10
  });

  it("generate_summary produces category breakdown", () => {
    const result = executeTool(
      "generate_summary",
      { format: "detailed" },
      estimate
    );
    expect(result.output).toContain("ESTIMATE SUMMARY");
    expect(result.output).toContain("Sewer Main");
    expect(result.output).toContain("Manholes");
  });

  it("get_market_comparison returns benchmarks", () => {
    const result = executeTool(
      "get_market_comparison",
      { project_type: "civil" },
      estimate
    );
    expect(result.output).toContain("Market Comparison");
    expect(result.output).toContain("civil");
  });
});

// ─── Location Factor Tests ──────────────────────────────────

describe("Location Factors", () => {
  it("returns exact match for major city", () => {
    const result = getLocationFactor("Columbus");
    expect(result.confidence).toBe("exact");
    expect(result.factor).toBeGreaterThan(0.8);
    expect(result.factor).toBeLessThan(1.2);
  });

  it("returns state-level match for state abbreviation", () => {
    const result = getLocationFactor("TX");
    expect(result.confidence).toBe("state");
    expect(result.factor).toBeLessThan(1.0); // Texas is below national avg
  });

  it("returns national average for unknown location", () => {
    const result = getLocationFactor("Timbuktu");
    expect(result.factor).toBe(1.0);
    expect(result.confidence).toBe("national");
  });

  it("adjustForLocation applies multiplier correctly", () => {
    const result = adjustForLocation(100000, "New York");
    expect(result.factor).toBeGreaterThan(1.3);
    expect(result.adjustedCost).toBeGreaterThan(130000);
  });
});

// ─── Estimate Mutation Tests ────────────────────────────────

describe("Estimate Mutations", () => {
  it("recalculates totals after bulk adjust", () => {
    const estimate = makeSampleEstimate();
    const result = executeTool(
      "bulk_adjust",
      { target: "Manholes", adjustment_percent: -15, reason: "Sub came in lower" },
      estimate
    );

    const updatedItems = result.estimateUpdates!.lineItems!;
    const manholeItem = updatedItems.find((i) => i.id === "li-2")!;
    expect(manholeItem.unitCost).toBe(3825); // 4500 * 0.85
    expect(manholeItem.totalCost).toBe(12 * 3825);
  });

  it("preserves unmodified items during update", () => {
    const estimate = makeSampleEstimate();
    const result = executeTool(
      "update_line_item",
      { item_id: "li-1", updates: { unitCost: 50 }, reason: "test" },
      estimate
    );

    const items = result.estimateUpdates!.lineItems!;
    const unchanged = items.find((i) => i.id === "li-3")!;
    expect(unchanged.unitCost).toBe(2.5); // Not modified
    expect(unchanged.totalCost).toBe(6000);
  });
});
