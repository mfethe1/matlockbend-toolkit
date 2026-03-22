/**
 * NIC Scanner Tests — "Not In Contract" Assassin
 */

import { describe, it, expect } from "vitest";
import { scanTextForNIC, applyNICExclusionsToLineItems, NIC_PATTERNS } from "@/lib/nic-scanner";
import type { LineItem } from "@/types/estimate";

// ─── Pattern Detection ────────────────────────────────────────────────────────

describe("NIC Pattern Detection", () => {
  it("detects plain NIC abbreviation", () => {
    expect(scanTextForNIC(["Sidewalk NIC"])).toHaveLength(1);
  });
  it("detects 'Not in Contract' case-insensitive", () => {
    expect(scanTextForNIC(["Landscaping — NOT IN CONTRACT"])).toHaveLength(1);
  });
  it("detects 'By Others'", () => {
    expect(scanTextForNIC(["Electrical rough-in by others"])).toHaveLength(1);
  });
  it("detects FBO", () => {
    expect(scanTextForNIC(["HVAC equipment FBO"])).toHaveLength(1);
  });
  it("detects GC to Provide", () => {
    expect(scanTextForNIC(["Temporary fencing — GC to provide"])).toHaveLength(1);
  });
  it("detects Owner Furnished", () => {
    expect(scanTextForNIC(["Kitchen appliances — owner furnished"])).toHaveLength(1);
  });
  it("detects Future Phase", () => {
    expect(scanTextForNIC(["Parking lot — future phase"])).toHaveLength(1);
  });
  it("detects By Owner", () => {
    expect(scanTextForNIC(["Site signage by owner"])).toHaveLength(1);
  });
  it("detects OFCI", () => {
    expect(scanTextForNIC(["Generator — OFCI"])).toHaveLength(1);
  });
  it("detects Phase 2", () => {
    expect(scanTextForNIC(["Mezzanine — Phase 2"])).toHaveLength(1);
  });
  it("does NOT flag normal scope", () => {
    const normal = [
      "Concrete flatwork 4000 PSI",
      "Install exterior sidewalk 4 inch depth",
      "Curb and gutter Type 2",
      "Install 200A electrical panel",
    ];
    expect(scanTextForNIC(normal)).toHaveLength(0);
  });
  it("handles empty array", () => {
    expect(scanTextForNIC([])).toHaveLength(0);
  });
  it("returns one match per text even if multiple patterns match", () => {
    expect(scanTextForNIC(["Sidewalk NIC by others"])).toHaveLength(1);
  });
});

// ─── Cost Zeroing ─────────────────────────────────────────────────────────────

describe("applyNICExclusionsToLineItems", () => {
  const makeItem = (overrides: Partial<LineItem> = {}): LineItem => ({
    id: "item-1", category: "Concrete", description: "Exterior Sidewalk 4 inch",
    quantity: 1450, unit: "SF", unitCost: 8.50, totalCost: 12325,
    confidence: 0.92, source: "ai", ...overrides,
  });

  it("zeroes cost for matched NIC item", () => {
    const { items, totalExcluded, exclusionCount } = applyNICExclusionsToLineItems(
      [makeItem({ totalCost: 15200 })],
      [{ item: "sidewalk", note: "Sidewalk by others", costImpact: 0 }]
    );
    expect(items[0].totalCost).toBe(0);
    expect(items[0].nicExcluded).toBe(true);
    expect(totalExcluded).toBe(15200);
    expect(exclusionCount).toBe(1);
  });

  it("does not zero unrelated items", () => {
    const { items } = applyNICExclusionsToLineItems(
      [
        makeItem({ description: "Exterior Sidewalk", totalCost: 15200 }),
        makeItem({ id: "item-2", description: "Foundation Slab", totalCost: 32000 }),
      ],
      [{ item: "sidewalk", note: "By others", costImpact: 0 }]
    );
    expect(items[0].totalCost).toBe(0);
    expect(items[1].totalCost).toBe(32000);
  });

  it("returns unchanged when no exclusions", () => {
    const { items, totalExcluded } = applyNICExclusionsToLineItems([makeItem()], []);
    expect(items[0].totalCost).toBe(12325);
    expect(totalExcluded).toBe(0);
  });

  it("sets source to manual for NIC items", () => {
    const { items } = applyNICExclusionsToLineItems(
      [makeItem({ description: "Exterior Sidewalk" })],
      [{ item: "sidewalk", note: "By others", costImpact: 0 }]
    );
    expect(items[0].source).toBe("manual");
  });

  it("handles multiple exclusions", () => {
    const { totalExcluded, exclusionCount } = applyNICExclusionsToLineItems(
      [
        makeItem({ id: "1", description: "Exterior Sidewalk", totalCost: 15000 }),
        makeItem({ id: "2", description: "Temporary fencing", totalCost: 4500 }),
        makeItem({ id: "3", description: "Foundation slab", totalCost: 40000 }),
      ],
      [
        { item: "sidewalk", note: "Sidewalk by others", costImpact: 0 },
        { item: "fencing", note: "GC to provide fencing", costImpact: 0 },
      ]
    );
    expect(totalExcluded).toBe(19500);
    expect(exclusionCount).toBe(2);
  });
});
