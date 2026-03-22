import { describe, expect, it } from "vitest";
import { deriveProjectName } from "../src/lib/estimate-engine";
import type { ExtractionResult } from "../src/lib/extraction";

function buildExtraction(overrides: Partial<ExtractionResult> = {}): ExtractionResult {
  return {
    rooms: [],
    materials_noted: [],
    overall_dimensions: "",
    specs: [],
    ...overrides,
  };
}

describe("deriveProjectName", () => {
  it("prefers a clean project_name_hint", () => {
    const extraction = buildExtraction({
      project_name_hint: "Creek Park Utility Upgrade",
      overall_dimensions: "Doc 1: noisy extraction text",
    });

    expect(deriveProjectName(extraction)).toBe("Creek Park Utility Upgrade");
  });

  it("extracts quoted project names from long analysis blobs", () => {
    const extraction = buildExtraction({
      overall_dimensions:
        "Doc 1: Two-story residential exterior visible | Doc 2: Handwritten sewer field notes for 'Creek Park' project. Documents 25 manhole stations.",
    });

    expect(deriveProjectName(extraction)).toBe("Creek Park");
  });

  it("falls back to a meaningful truncated phrase when no clean name exists", () => {
    const extraction = buildExtraction({
      overall_dimensions:
        "Doc 1: long technical analysis with no explicit title but describing utility relocation and conflict checks for all sheets and quantities",
    });

    expect(deriveProjectName(extraction)).toBe("long technical analysis with no explicit title but descri...");
    expect(deriveProjectName(extraction).length).toBeLessThanOrEqual(60);
  });

  it("falls back to Untitled Project when extraction has no useful name", () => {
    const extraction = buildExtraction({
      overall_dimensions: "",
      project_name_hint: "",
    });

    expect(deriveProjectName(extraction)).toBe("Untitled Project");
  });
});
