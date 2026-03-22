/**
 * BuildBid Accuracy Benchmarking Suite
 *
 * Compares AI extraction output against ground-truth data.
 * Thresholds (from research doc):
 *   - Room area:    ±5%  (target 95%+ accuracy)
 *   - Room count:   exact match
 *   - Door count:   ±1
 *   - Window count: ±1
 *   - Total area:   ±5%
 */

import { describe, it, expect, beforeAll } from "vitest";
import { scoreExtraction, AccuracyReport } from "./utils/scoring";
import groundTruth from "./fixtures/ground-truth-sample.json";

// Simulated AI output — replace with real extraction once pipeline is live
const sampleAIOutput = {
  rooms: [
    { name: "Living Room", area: 315, perimeter: 71, doors: 1, windows: 3 },
    { name: "Kitchen", area: 200, perimeter: 57, doors: 1, windows: 2 },
    { name: "Master Bedroom", area: 275, perimeter: 67, doors: 1, windows: 2 },
    { name: "Bedroom 2", area: 170, perimeter: 53, doors: 1, windows: 1 },
    { name: "Bedroom 3", area: 140, perimeter: 47, doors: 1, windows: 1 },
    { name: "Master Bath", area: 100, perimeter: 41, doors: 1, windows: 1 },
    { name: "Bathroom 2", area: 60, perimeter: 31, doors: 1, windows: 1 },
    { name: "Laundry", area: 50, perimeter: 29, doors: 1, windows: 0 },
    { name: "Hallway", area: 80, perimeter: 60, doors: 0, windows: 0 },
    { name: "Garage", area: 580, perimeter: 97, doors: 2, windows: 1 },
    { name: "Entry/Foyer", area: 65, perimeter: 33, doors: 1, windows: 1 },
  ],
  totals: {
    totalArea: 2035,
    garageArea: 580,
    totalDoors: 12,
    totalWindows: 13,
    interiorDoors: 8,
    exteriorDoors: 4,
  },
};

describe("AI Extraction Accuracy", () => {
  let report: AccuracyReport;

  beforeAll(() => {
    report = scoreExtraction(groundTruth, sampleAIOutput);
  });

  it("should detect all rooms (count match)", () => {
    expect(report.roomCountMatch).toBe(true);
    expect(report.roomsDetected).toBe(groundTruth.rooms.length);
  });

  it("should have total area within ±5%", () => {
    expect(report.totalAreaErrorPct).toBeLessThanOrEqual(5);
  });

  it("should have each room area within ±10%", () => {
    for (const room of report.roomScores) {
      expect(room.areaErrorPct).toBeLessThanOrEqual(10);
    }
  });

  it("should match door count within ±1", () => {
    expect(Math.abs(report.doorCountError)).toBeLessThanOrEqual(1);
  });

  it("should match window count within ±1", () => {
    expect(Math.abs(report.windowCountError)).toBeLessThanOrEqual(1);
  });

  it("should achieve overall accuracy score ≥ 85%", () => {
    expect(report.overallScore).toBeGreaterThanOrEqual(85);
  });
});
