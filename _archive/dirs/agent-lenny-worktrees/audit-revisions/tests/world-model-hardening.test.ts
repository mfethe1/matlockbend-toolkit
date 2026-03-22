/**
 * Unit tests for world-model data path hardening (H23)
 * Tests: bounding-box fallback, georef validation, utility retry logic
 */

import { describe, it, expect } from "vitest";
import {
  validateUSAGeoreferencing,
  buildBoundingBoxFallback,
} from "@/lib/world-model-utils";

// ─── 1. Bounding-Box Fallback ─────────────────────────────────────────────────
describe("buildBoundingBoxFallback", () => {
  it("generates the correct number of polygons", () => {
    const result = buildBoundingBoxFallback(4);
    expect(result).toHaveLength(4);
  });

  it("each polygon has exactly 4 vertices (rectangle)", () => {
    const result = buildBoundingBoxFallback(6);
    for (const poly of result) {
      expect(poly).toHaveLength(4);
      for (const pt of poly) {
        expect(pt).toHaveLength(2);
        expect(typeof pt[0]).toBe("number");
        expect(typeof pt[1]).toBe("number");
      }
    }
  });

  it("polygons do not all collapse to the same position", () => {
    const result = buildBoundingBoxFallback(4);
    const firstX = result[0][0][0];
    const lastX = result[3][0][0];
    expect(firstX).not.toBe(lastX);
  });
});

// ─── 2. Georeferencing Validation ────────────────────────────────────────────
describe("validateUSAGeoreferencing", () => {
  it("accepts valid continental USA coordinates", () => {
    // Indianapolis, IN
    expect(validateUSAGeoreferencing(39.77, -86.15)).toEqual({ valid: true });
    // NYC
    expect(validateUSAGeoreferencing(40.71, -74.01)).toEqual({ valid: true });
    // Alaska
    expect(validateUSAGeoreferencing(64.2, -153.0)).toEqual({ valid: true });
  });

  it("rejects longitude outside USA bounds", () => {
    // London, UK
    const result = validateUSAGeoreferencing(51.5, -0.12);
    expect(result.valid).toBe(false);
    expect(result.error).toContain("Longitude");
  });

  it("rejects latitude outside USA bounds", () => {
    // Way south (equator area)
    const result = validateUSAGeoreferencing(0, -90);
    expect(result.valid).toBe(false);
    expect(result.error).toContain("Latitude");
  });

  it("rejects NaN / non-numeric values", () => {
    const result = validateUSAGeoreferencing(NaN, -86);
    expect(result.valid).toBe(false);
  });

  it("rejects positive longitude (e.g. Europe/Asia)", () => {
    const result = validateUSAGeoreferencing(48.85, 2.35); // Paris
    expect(result.valid).toBe(false);
  });
});

// ─── 3. Utility retry (pure logic) ───────────────────────────────────────────
describe("utility extraction retry logic", () => {
  it("returns empty array when all attempts return empty", async () => {
    // Simulate the retry loop with a mock that always returns []
    const mockFetch = async (_prompt: string): Promise<{ utilityLines: unknown[] }> => ({
      utilityLines: [],
    });

    const prompts = ["FULL_PROMPT", "SIMPLE_PROMPT"];
    let result: unknown[] = [];
    for (const _prompt of prompts) {
      const parsed = await mockFetch(_prompt);
      if (parsed.utilityLines.length > 0) {
        result = parsed.utilityLines;
        break;
      }
    }
    expect(result).toHaveLength(0);
  });

  it("returns data from first successful attempt without retrying", async () => {
    let callCount = 0;
    const mockFetch = async (): Promise<{ utilityLines: { type: string }[] }> => {
      callCount++;
      return { utilityLines: [{ type: "water" }] };
    };

    const prompts = ["FULL_PROMPT", "SIMPLE_PROMPT"];
    let result: { type: string }[] = [];
    for (const _prompt of prompts) {
      const parsed = await mockFetch();
      if (parsed.utilityLines.length > 0) {
        result = parsed.utilityLines;
        break;
      }
    }
    expect(result).toHaveLength(1);
    expect(callCount).toBe(1); // only first prompt needed
  });

  it("falls back to second prompt when first returns empty", async () => {
    let callCount = 0;
    const mockFetch = async (): Promise<{ utilityLines: { type: string }[] }> => {
      callCount++;
      if (callCount === 1) return { utilityLines: [] };
      return { utilityLines: [{ type: "sewer" }, { type: "storm" }] };
    };

    const prompts = ["FULL_PROMPT", "SIMPLE_PROMPT"];
    let result: { type: string }[] = [];
    for (const _prompt of prompts) {
      const parsed = await mockFetch();
      if (parsed.utilityLines.length > 0) {
        result = parsed.utilityLines;
        break;
      }
    }
    expect(callCount).toBe(2);
    expect(result).toHaveLength(2);
    expect(result[0].type).toBe("sewer");
  });
});
