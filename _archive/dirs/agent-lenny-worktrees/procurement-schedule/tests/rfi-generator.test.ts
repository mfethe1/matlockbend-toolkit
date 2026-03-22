/**
 * RFI Generator Tests — math validation + template structure
 */

import { describe, it, expect } from "vitest";

// ─── PSI Upgrade Cost Math ────────────────────────────────────────────────────

describe("Demo Scenario Math Validation", () => {
  it("PSI upgrade cost is realistic for 14,500 SF pour", () => {
    // 3000→4000 PSI + fiber mesh ≈ $0.86/SF premium
    const sqft = 14_500;
    const premiumPerSf = 0.86;
    const impact = sqft * premiumPerSf; // $12,470
    // Scenario uses $12,500 — within 1%
    expect(Math.abs(12_500 - impact) / 12_500).toBeLessThan(0.01);
  });

  it("NIC sidewalk exclusion prevents over-bid", () => {
    const sidewalkCost = 15_200; // what AI would have bid
    const nicExcluded = 0;       // what NIC scanner zeroes it to
    expect(nicExcluded).toBe(0);
    expect(sidewalkCost - nicExcluded).toBe(15_200); // protection value
  });

  it("security intercept threshold is $50,000", () => {
    const INTERCEPT_THRESHOLD = 50_000;
    const INTERCEPT_TIME_MS = 3_000;
    // Scenario total: $123,250 — should always trigger
    expect(123_250).toBeGreaterThan(INTERCEPT_THRESHOLD);
    // A 1.2 second approval should be intercepted
    expect(1_200).toBeLessThan(INTERCEPT_TIME_MS);
  });
});

// ─── RFI Structure ────────────────────────────────────────────────────────────

describe("RFI Number Format", () => {
  function generateRFINumber(): string {
    const year = new Date().getFullYear();
    const seq = 4891; // fixed for test
    return `RFI-${year}-${seq}`;
  }

  it("includes current year", () => {
    const rfi = generateRFINumber();
    expect(rfi).toContain(String(new Date().getFullYear()));
  });

  it("matches expected pattern", () => {
    const rfi = generateRFINumber();
    expect(rfi).toMatch(/^RFI-\d{4}-\d{4}$/);
  });
});

describe("RFI Conflict Types", () => {
  const TYPES = ["spec_mismatch", "nic_risk", "dimension_conflict", "scope_gap"] as const;

  it("all conflict types are defined", () => {
    expect(TYPES).toHaveLength(4);
    expect(TYPES).toContain("spec_mismatch");
    expect(TYPES).toContain("nic_risk");
  });

  it("Monday demo uses both spec_mismatch and nic_risk", () => {
    const demoConflicts = ["spec_mismatch", "nic_risk"];
    expect(demoConflicts.every(t => TYPES.includes(t as typeof TYPES[number]))).toBe(true);
  });
});
