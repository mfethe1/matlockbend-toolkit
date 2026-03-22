import { describe, it, expect } from "vitest";
import { partitionByTrade, getDivisionInfo, getAllDivisions } from "@/lib/trade-partitioning";
import type { LineItem } from "@/types/estimate";

function makeItem(overrides: Partial<LineItem> & { description: string }): LineItem {
  return {
    id: `test-${Math.random().toString(36).slice(2, 8)}`,
    description: overrides.description,
    category: overrides.category || "General",
    quantity: overrides.quantity ?? 1,
    unit: overrides.unit || "LS",
    unitCost: overrides.unitCost ?? 1000,
    totalCost: overrides.totalCost ?? (overrides.quantity ?? 1) * (overrides.unitCost ?? 1000),
    confidence: overrides.confidence ?? 85,
    source: (overrides.source as LineItem["source"]) || "ai",
    notes: overrides.notes || "",
  };
}

describe("trade-partitioning", () => {
  describe("partitionByTrade", () => {
    it("classifies concrete items to Division 03", () => {
      const items = [
        makeItem({ description: "4\" concrete slab on grade", category: "Concrete" }),
        makeItem({ description: "Continuous footing 24\"x12\"", category: "Foundation" }),
        makeItem({ description: "Rebar #4 @ 12\" O.C.", totalCost: 5000 }),
      ];
      const result = partitionByTrade(items);
      const concretePkg = result.packages.find((p) => p.divisionCode === "03");
      expect(concretePkg).toBeDefined();
      expect(concretePkg!.itemCount).toBe(3);
      expect(concretePkg!.subtotal).toBeGreaterThan(0);
    });

    it("classifies electrical items to Division 26", () => {
      const items = [
        makeItem({ description: "200A main electrical panel" }),
        makeItem({ description: "Wiring - 12/2 Romex per circuit" }),
        makeItem({ description: "LED recessed lighting fixtures", category: "Electrical" }),
      ];
      const result = partitionByTrade(items);
      const elecPkg = result.packages.find((p) => p.divisionCode === "26");
      expect(elecPkg).toBeDefined();
      expect(elecPkg!.itemCount).toBe(3);
    });

    it("classifies plumbing items to Division 22", () => {
      const items = [
        makeItem({ description: "Plumbing rough-in, 2 bath layout" }),
        makeItem({ description: "50 gal water heater installation" }),
        makeItem({ description: "Kitchen sink double-bowl stainless" }),
      ];
      const result = partitionByTrade(items);
      const plumbPkg = result.packages.find((p) => p.divisionCode === "22");
      expect(plumbPkg).toBeDefined();
      expect(plumbPkg!.itemCount).toBe(3);
    });

    it("classifies earthwork items to Division 31", () => {
      const items = [
        makeItem({ description: "Mass grading, 12,000 CY cut" }),
        makeItem({ description: "Trench excavation for utilities" }),
        makeItem({ description: "Compaction testing at subgrade" }),
      ];
      const result = partitionByTrade(items);
      const earthPkg = result.packages.find((p) => p.divisionCode === "31");
      expect(earthPkg).toBeDefined();
      expect(earthPkg!.itemCount).toBeGreaterThanOrEqual(2);
    });

    it("classifies utility items to Division 33", () => {
      const items = [
        makeItem({ description: "8\" PVC sanitary sewer main, 1200 LF" }),
        makeItem({ description: "48\" precast manhole, 8' deep" }),
        makeItem({ description: "Fire hydrant assembly with valve" }),
        makeItem({ description: "Storm drain 24\" RCP" }),
      ];
      const result = partitionByTrade(items);
      const utilPkg = result.packages.find((p) => p.divisionCode === "33");
      expect(utilPkg).toBeDefined();
      expect(utilPkg!.itemCount).toBeGreaterThanOrEqual(3);
    });

    it("classifies HVAC items to Division 23", () => {
      const items = [
        makeItem({ description: "2-ton heat pump split system" }),
        makeItem({ description: "Ductwork - supply and return" }),
        makeItem({ description: "Programmable thermostat" }),
      ];
      const result = partitionByTrade(items);
      const hvacPkg = result.packages.find((p) => p.divisionCode === "23");
      expect(hvacPkg).toBeDefined();
      expect(hvacPkg!.itemCount).toBe(3);
    });

    it("classifies finishes to Division 09", () => {
      const items = [
        makeItem({ description: "Drywall 1/2\" hang and finish Level 4" }),
        makeItem({ description: "Interior paint, 2 coats latex" }),
        makeItem({ description: "Luxury vinyl plank flooring" }),
        makeItem({ description: "Ceramic tile - bathroom" }),
      ];
      const result = partitionByTrade(items);
      const finPkg = result.packages.find((p) => p.divisionCode === "09");
      expect(finPkg).toBeDefined();
      expect(finPkg!.itemCount).toBe(4);
    });

    it("puts unmatched items in unclassified", () => {
      const items = [
        makeItem({ description: "Miscellaneous unforeseen widget XZ-99" }),
      ];
      const result = partitionByTrade(items);
      expect(result.unclassified.length).toBe(1);
      expect(result.unclassified[0].description).toContain("XZ-99");
    });

    it("handles empty input gracefully", () => {
      const result = partitionByTrade([]);
      expect(result.packages).toHaveLength(0);
      expect(result.unclassified).toHaveLength(0);
      expect(result.totalValue).toBe(0);
      expect(result.packageCount).toBe(0);
    });

    it("calculates correct totals", () => {
      const items = [
        makeItem({ description: "Concrete slab", totalCost: 50000 }),
        makeItem({ description: "Electrical panel", totalCost: 8000 }),
        makeItem({ description: "Plumbing rough-in", totalCost: 12000 }),
      ];
      const result = partitionByTrade(items);
      expect(result.totalValue).toBe(70000);
    });

    it("sorts packages by subtotal descending", () => {
      const items = [
        makeItem({ description: "Electrical panel", totalCost: 5000 }),
        makeItem({ description: "Concrete slab", totalCost: 50000 }),
        makeItem({ description: "Plumbing rough-in", totalCost: 20000 }),
      ];
      const result = partitionByTrade(items);
      for (let i = 0; i < result.packages.length - 1; i++) {
        expect(result.packages[i].subtotal).toBeGreaterThanOrEqual(
          result.packages[i + 1].subtotal,
        );
      }
    });

    it("identifies self-perform packages for small scope", () => {
      const items = [
        makeItem({ description: "General conditions/mobilization", totalCost: 15000 }),
        makeItem({ description: "Concrete slab", totalCost: 50000 }),
        makeItem({ description: "Temporary fence", totalCost: 3000 }),
      ];
      const result = partitionByTrade(items);
      // Div 01 is always self-perform
      expect(result.selfPerformPackages).toContain("01");
    });

    it("handles mixed civil+residential line items", () => {
      const items = [
        makeItem({ description: "8\" PVC sanitary sewer main" }),
        makeItem({ description: "Drywall hang and finish" }),
        makeItem({ description: "Asphalt paving 2\" overlay" }),
        makeItem({ description: "Roofing architectural shingles" }),
        makeItem({ description: "Foundation concrete footing" }),
      ];
      const result = partitionByTrade(items);
      expect(result.packageCount).toBeGreaterThanOrEqual(4);
      expect(result.unclassified.length).toBe(0);
    });
  });

  describe("getDivisionInfo", () => {
    it("returns division info for valid codes", () => {
      const div03 = getDivisionInfo("03");
      expect(div03).toBeDefined();
      expect(div03!.name).toBe("Concrete");
      expect(div03!.icon).toBe("🧱");
    });

    it("returns undefined for invalid codes", () => {
      expect(getDivisionInfo("99")).toBeUndefined();
    });
  });

  describe("getAllDivisions", () => {
    it("returns all defined divisions", () => {
      const divs = getAllDivisions();
      expect(divs.length).toBeGreaterThanOrEqual(15);
      const codes = divs.map((d) => d.code);
      expect(codes).toContain("03");
      expect(codes).toContain("26");
      expect(codes).toContain("33");
    });
  });
});
