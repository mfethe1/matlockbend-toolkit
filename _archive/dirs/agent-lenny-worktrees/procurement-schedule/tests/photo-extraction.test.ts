/**
 * Photo Extraction Pipeline Tests
 * Validates photo detection, scope mapping, and estimate generation from photos
 */

import { describe, it, expect } from "vitest";
import {
  isPhotoFile,
  normalizeMimeType,
  photoToExtractionResult,
  type PhotoExtractionResult,
} from "@/lib/extraction";
import { generatePhotoScopeLineItems } from "@/lib/estimate-engine";

// ─── File Detection ───────────────────────────────────────────────────────────

describe("isPhotoFile()", () => {
  it("detects JPG as photo", () => {
    expect(isPhotoFile("site-photo.jpg", "image/jpeg")).toBe(true);
  });
  it("detects JPEG as photo", () => {
    expect(isPhotoFile("front-elevation.jpeg", "image/jpeg")).toBe(true);
  });
  it("detects PNG as photo", () => {
    expect(isPhotoFile("damage-report.png", "image/png")).toBe(true);
  });
  it("detects WebP as photo", () => {
    expect(isPhotoFile("roof-damage.webp", "image/webp")).toBe(true);
  });
  it("does NOT classify PDF as photo", () => {
    expect(isPhotoFile("floor-plan.pdf", "application/pdf")).toBe(false);
  });
  it("does NOT classify DWG as photo", () => {
    expect(isPhotoFile("structural.dwg", "application/octet-stream")).toBe(false);
  });
  it("does NOT classify DXF as photo", () => {
    expect(isPhotoFile("site-plan.dxf", "application/octet-stream")).toBe(false);
  });
});

// ─── MIME Normalization ───────────────────────────────────────────────────────

describe("normalizeMimeType()", () => {
  it("normalizes image/jpg to image/jpeg", () => {
    expect(normalizeMimeType("image/jpg")).toBe("image/jpeg");
  });
  it("passes through image/jpeg unchanged", () => {
    expect(normalizeMimeType("image/jpeg")).toBe("image/jpeg");
  });
  it("passes through image/png unchanged", () => {
    expect(normalizeMimeType("image/png")).toBe("image/png");
  });
  it("falls back to image/jpeg for empty string", () => {
    expect(normalizeMimeType("")).toBe("image/jpeg");
  });
  it("falls back for octet-stream", () => {
    expect(normalizeMimeType("application/octet-stream")).toBe("image/jpeg");
  });
});

// ─── Photo → ExtractionResult Conversion ─────────────────────────────────────

describe("photoToExtractionResult()", () => {
  const samplePhoto: PhotoExtractionResult = {
    photo_type: "exterior",
    estimated_areas: [
      { scope: "Exterior wall siding - south face", quantity: 1200, unit: "SF", confidence: "medium" },
      { scope: "Roof area visible", quantity: 850, unit: "SF", confidence: "low" },
      { scope: "Gutter replacement", quantity: 180, unit: "LF", confidence: "high" },
    ],
    materials_visible: ["Vinyl siding — weathered", "Asphalt shingles — granule loss"],
    conditions: ["South wall: paint peeling", "Soffit: minor damage at two corners"],
    trade_scopes: ["Siding replacement", "Fascia repair ~40 LF"],
    nic_visible: [],
    description: "Two-story residential exterior",
    confidence_pct: 68,
  };

  it("creates rooms from estimated_areas + trade_scopes", () => {
    const result = photoToExtractionResult(samplePhoto);
    // 3 from estimated_areas + trade_scopes that aren't dupes/inspections
    expect(result.rooms.length).toBeGreaterThanOrEqual(3);
  });

  it("SF areas map to area_sf with confidence multiplier", () => {
    const result = photoToExtractionResult(samplePhoto);
    const wallRoom = result.rooms.find(r => r.name.includes("siding") && r.area_sf > 0);
    // medium confidence = 1.1x → 1200 * 1.1 = 1320
    expect(wallRoom?.area_sf).toBe(1320);
  });

  it("LF areas map to perimeter_lf (high confidence = no multiplier)", () => {
    const result = photoToExtractionResult(samplePhoto);
    const gutterRoom = result.rooms.find(r => r.name.includes("Gutter"));
    // high confidence = 1.0x → 180 unchanged
    expect(gutterRoom?.perimeter_lf).toBe(180);
  });

  it("materials_visible → materials_noted", () => {
    const result = photoToExtractionResult(samplePhoto);
    expect(result.materials_noted).toContain("Vinyl siding — weathered");
    expect(result.materials_noted).toContain("Asphalt shingles — granule loss");
  });

  it("conditions and trade_scopes → specs", () => {
    const result = photoToExtractionResult(samplePhoto);
    expect(result.specs.some(s => s.includes("paint peeling"))).toBe(true);
    expect(result.specs.some(s => s.includes("Siding replacement"))).toBe(true);
  });

  it("description → overall_dimensions", () => {
    const result = photoToExtractionResult(samplePhoto);
    expect(result.overall_dimensions).toBe("Two-story residential exterior");
  });

  it("all rooms have room_type 'other'", () => {
    const result = photoToExtractionResult(samplePhoto);
    expect(result.rooms.every(r => r.room_type === "other")).toBe(true);
  });
});

// ─── Photo Scope → Line Items ─────────────────────────────────────────────────

describe("generatePhotoScopeLineItems()", () => {
  it("generates roofing line item for roof scope", () => {
    const items = generatePhotoScopeLineItems("Roof area — asphalt shingles", 850, 0, "National Average");
    expect(items).toHaveLength(1);
    expect(items[0].category).toBe("Roofing");
    expect(items[0].quantity).toBe(850);
    expect(items[0].totalCost).toBeGreaterThan(0);
  });

  it("generates siding line item for siding scope", () => {
    const items = generatePhotoScopeLineItems("Vinyl siding — south face", 1200, 0, "National Average");
    expect(items).toHaveLength(1);
    expect(items[0].category).toBe("Exterior");
    expect(items[0].quantity).toBe(1200);
  });

  it("generates painting line item for exterior paint scope", () => {
    const items = generatePhotoScopeLineItems("Exterior paint — repaint all walls", 900, 0, "National Average");
    expect(items).toHaveLength(1);
    expect(items[0].category).toBe("Painting");
  });

  it("generates concrete line item for concrete scope", () => {
    const items = generatePhotoScopeLineItems("Concrete flatwork — driveway apron", 400, 0, "National Average");
    expect(items).toHaveLength(1);
    expect(items[0].category).toBe("Concrete");
  });

  it("generates fencing line item using LF", () => {
    const items = generatePhotoScopeLineItems("Fence replacement", 0, 120, "National Average");
    expect(items).toHaveLength(1);
    expect(items[0].unit).toBe("LF");
    expect(items[0].quantity).toBe(120);
  });

  it("returns empty array when quantity is 0 for all units", () => {
    const items = generatePhotoScopeLineItems("Vinyl siding replacement", 0, 0, "National Average");
    expect(items).toHaveLength(0);
  });

  it("returns empty array for unrecognized scope", () => {
    const items = generatePhotoScopeLineItems("Generic construction work xyz", 500, 0, "National Average");
    expect(items).toHaveLength(0);
  });

  it("includes '(from site photo)' in description", () => {
    const items = generatePhotoScopeLineItems("Roof area replacement", 800, 0, "National Average");
    expect(items[0]?.description).toContain("from site photo");
  });

  it("has confidence < 0.8 (photos are inherently uncertain)", () => {
    const items = generatePhotoScopeLineItems("Asphalt shingles — roof replacement", 1000, 0, "National Average");
    expect(items[0]?.confidence).toBeLessThan(0.8);
  });

  it("applies cost correctly (totalCost = quantity × unitCost)", () => {
    const items = generatePhotoScopeLineItems("Roof area — shingles", 1000, 0, "National Average");
    if (items.length > 0) {
      expect(items[0].totalCost).toBeCloseTo(items[0].quantity * items[0].unitCost, 2);
    }
  });
});
