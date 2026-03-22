import { describe, expect, it } from "vitest";
import { validate3DModelConsistency } from "@/lib/3d/qa-gate";

describe("3D QA gate", () => {
  it("passes for dimensionally sane and trade-coherent payloads", () => {
    const result = validate3DModelConsistency({
      estimate: {
        lineItems: [
          {
            id: "li-1",
            category: "Plumbing",
            description: "8 inch sewer pipe",
            quantity: 120,
            unit: "LF",
            unitCost: 50,
            totalCost: 6000,
            confidence: 0.9,
            source: "manual",
          },
          {
            id: "li-2",
            category: "Concrete",
            description: "Foundation slab",
            quantity: 1,
            unit: "EA",
            unitCost: 3000,
            totalCost: 3000,
            confidence: 0.9,
            source: "manual",
          },
        ],
      },
      model: {
        scene: { width_ft: 120, depth_ft: 80 },
        objects: [
          {
            type: "pipe",
            label: "main sewer run",
            geometry: { dimensions: { height: 1.2 } },
            data: { quantity: 120, description: "8 inch sewer pipe" },
          },
          {
            type: "slab",
            label: "foundation slab",
            geometry: { dimensions: { height: 0.5 } },
            data: { quantity: 1, description: "foundation slab" },
          },
        ],
        tradeLayers: ["plumbing", "concrete"],
      },
    });

    expect(result.pass).toBe(true);
    expect(result.score).toBeGreaterThanOrEqual(70);
    expect(result.findings.filter((f) => f.severity === "critical")).toHaveLength(0);
  });

  it("fails when dimensions are zero/non-physical", () => {
    const result = validate3DModelConsistency({
      estimate: {
        lineItems: [
          {
            id: "li-1",
            category: "Plumbing",
            description: "PVC storm pipe",
            quantity: 100,
            unit: "LF",
            unitCost: 40,
            totalCost: 4000,
            confidence: 0.9,
            source: "manual",
          },
        ],
      },
      model: {
        bounds: { minX: 10, maxX: 10, minZ: 0, maxZ: 0 },
        pipes: [],
      },
    });

    expect(result.pass).toBe(false);
    expect(result.findings.some((f) => f.code === "DIMENSION_INVALID")).toBe(true);
  });

  it("flags low primitive coverage and missing trade markers when marker metadata exists", () => {
    const result = validate3DModelConsistency({
      estimate: {
        lineItems: [
          {
            id: "li-1",
            category: "Electrical",
            description: "2 inch conduit run",
            quantity: 200,
            unit: "LF",
            unitCost: 12,
            totalCost: 2400,
            confidence: 0.8,
            source: "manual",
          },
          {
            id: "li-2",
            category: "Plumbing",
            description: "Domestic water line",
            quantity: 150,
            unit: "LF",
            unitCost: 20,
            totalCost: 3000,
            confidence: 0.8,
            source: "manual",
          },
          {
            id: "li-3",
            category: "Concrete",
            description: "Equipment pad",
            quantity: 2,
            unit: "EA",
            unitCost: 400,
            totalCost: 800,
            confidence: 0.8,
            source: "manual",
          },
        ],
      },
      model: {
        scene: { width_ft: 200, depth_ft: 150 },
        objects: [
          {
            type: "conduit",
            label: "electrical conduit",
            geometry: { dimensions: { height: 0.2 } },
            data: { quantity: 200, description: "electrical conduit" },
          },
        ],
        tradeLayers: ["electrical"],
      },
    });

    expect(result.findings.some((f) => f.code === "LOW_PRIMITIVE_COVERAGE")).toBe(true);
    expect(result.findings.some((f) => f.code === "MISSING_TRADE_MARKERS")).toBe(true);
  });
});
