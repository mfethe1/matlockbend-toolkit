import { describe, it, expect, vi } from "vitest";
import type { EstimateContext } from "../../src/lib/agent/tools";

vi.mock("../../src/lib/estimate-agent-events", () => ({
  appendEstimateAgentEvent: vi.fn(async () => undefined),
}));

vi.mock("../../src/lib/estimate-storage", () => ({
  persistEstimateRevisioned: vi.fn(async () => ({ ok: true, revision: 1, storage: "test", durable: false })),
}));

const { executeTool } = await import("../../src/lib/agent/tools");

function makeContext(lineItems?: Array<Record<string, any>>): EstimateContext {
  const items =
    lineItems ??
    [
      {
        id: "li-1",
        category: "Concrete",
        description: "Concrete Sidewalk 4-inch",
        quantity: 100,
        unit: "SF",
        unitCost: 12,
        totalCost: 1200,
        confidence: 0.9,
        source: "ai",
      },
      {
        id: "li-2",
        category: "General",
        description: "Mobilization",
        quantity: 1,
        unit: "LS",
        unitCost: 2500,
        totalCost: 2500,
        confidence: 0.9,
        source: "ai",
      },
      {
        id: "li-3",
        category: "Concrete",
        description: "Concrete Curb and Gutter",
        quantity: 200,
        unit: "LF",
        unitCost: 18,
        totalCost: 3600,
        confidence: 0.9,
        source: "ai",
      },
    ];

  const subtotal = items.reduce((sum, item) => sum + Number(item.totalCost || 0), 0);

  return {
    estimateId: "est-1",
    userId: "user-1",
    dirty: false,
    data: {
      projectName: "Test Project",
      lineItems: items,
      markup: 20,
      subtotal,
      total: subtotal * 1.2,
      confidence: 0.9,
    },
  };
}

describe("agent/tools line item canonical resolution", () => {
  it("list_line_items exposes canonical IDs", async () => {
    const ctx = makeContext();
    const { result } = await executeTool("list_line_items", {}, ctx);

    expect(result).toContain("[li-1]");
    expect(result).toContain("[li-2]");
    expect(result).toContain("[li-3]");
  });

  it("resolve_line_item returns canonical line_item_id for description", async () => {
    const ctx = makeContext();
    const { result } = await executeTool("resolve_line_item", { item_description: "mobilization" }, ctx);

    expect(result).toContain("Resolved to line_item_id li-2");
  });

  it("remove_line_item rejects ambiguous description matches", async () => {
    const ctx = makeContext();

    const { result } = await executeTool("remove_line_item", { item_description: "Concrete" }, ctx);

    expect(result).toContain("ambiguous");
    expect(result).toContain("[li-1]");
    expect(result).toContain("[li-3]");
    expect(ctx.data.lineItems).toHaveLength(3);
  });

  it("repeated delete by description surfaces explicit not-found after first removal", async () => {
    const ctx = makeContext();

    const first = await executeTool("remove_line_item", { item_description: "Mobilization" }, ctx);
    expect(first.result).toContain("Removed [li-2]");
    expect(ctx.data.lineItems).toHaveLength(2);

    const second = await executeTool("remove_line_item", { item_description: "Mobilization" }, ctx);
    expect(second.result).toContain('No line item matches "Mobilization"');
    expect(second.result).toContain("list_line_items");
    expect(ctx.data.lineItems).toHaveLength(2);
  });

  it("edit_line_item mutates by exact line_item_id", async () => {
    const ctx = makeContext();

    const { result } = await executeTool(
      "edit_line_item",
      {
        line_item_id: "li-3",
        quantity: 300,
        unit_cost: 20,
      },
      ctx
    );

    expect(result).toContain("Updated [li-3]");
    const updated = ctx.data.lineItems.find((item: any) => item.id === "li-3");
    expect(updated.quantity).toBe(300);
    expect(updated.unitCost).toBe(20);
    expect(updated.totalCost).toBe(6000);
  });
});
