import { describe, expect, it } from "vitest";
import type { Estimate, LineItem } from "@/types/estimate";
import {
  attachProcurementScheduleAnalysis,
  buildProcurementScheduleAnalysis,
} from "@/lib/procurement/schedule-impact";

function makeLineItem(overrides: Partial<LineItem>): LineItem {
  return {
    id: "li-1",
    category: "Electrical",
    description: "Main switchgear",
    quantity: 1,
    unit: "EA",
    unitCost: 120000,
    totalCost: 120000,
    confidence: 0.9,
    source: "manual",
    ...overrides,
  };
}

function makeEstimate(overrides: Partial<Estimate>): Estimate {
  return {
    id: "est-1",
    projectName: "Test Project",
    createdAt: "2026-01-01",
    status: "review",
    rooms: [],
    lineItems: [makeLineItem({})],
    subtotal: 120000,
    markup: 15,
    total: 138000,
    confidence: 0.9,
    lowRange: 110000,
    highRange: 145000,
    blueprintUrl: "",
    ...overrides,
  };
}

describe("procurement schedule impact", () => {
  it("identifies long-lead items and computes release milestones", () => {
    const estimate = makeEstimate({
      scheduleStartDate: "2026-04-01",
      scheduleEndDate: "2026-12-01",
      lineItems: [
        makeLineItem({ id: "switchgear", description: "480V switchgear lineup" }),
        makeLineItem({
          id: "concrete",
          category: "Concrete",
          description: "4 inch slab on grade",
          unitCost: 20,
          totalCost: 12000,
        }),
      ],
    });

    const analysis = buildProcurementScheduleAnalysis(estimate, {
      referenceDate: "2026-03-01",
    });

    expect(analysis.longLeadItems.length).toBe(1);
    const item = analysis.longLeadItems[0];

    expect(item.lineItemId).toBe("switchgear");
    expect(item.isLongLead).toBe(true);
    expect(item.fabricationDurationDays).toBeGreaterThan(90);
    expect(item.shippingDurationDays).toBeGreaterThan(14);
    expect(item.mustReleaseBy <= item.neededOnSiteBy).toBe(true);
    expect(["critical", "high", "medium", "low"]).toContain(item.scheduleCriticality);
    expect(item.recommendedActions.length).toBeGreaterThan(0);
    expect(item.impactSummary).toContain("release by");
  });

  it("applies explicit defaults when schedule dates are missing", () => {
    const estimate = makeEstimate({
      createdAt: "2026-02-10",
      scheduleStartDate: undefined,
      scheduleEndDate: undefined,
      lineItems: [makeLineItem({ id: "hvac", description: "RTU-1 rooftop unit" })],
    });

    const analysis = buildProcurementScheduleAnalysis(estimate, {
      referenceDate: "2026-02-15",
    });

    expect(analysis.projectTimeline.assumedStartDate).toBe(true);
    expect(analysis.projectTimeline.assumedEndDate).toBe(true);
    expect(analysis.projectTimeline.durationDays).toBe(120);
    expect(
      analysis.assumptions.some((text) =>
        text.includes("defaulted to 120 days")
      )
    ).toBe(true);
  });

  it("annotates estimate line items with procurement impacts", () => {
    const estimate = makeEstimate({
      lineItems: [
        makeLineItem({ id: "steel", description: "Structural steel joists" }),
        makeLineItem({
          id: "temp-fence",
          category: "General Conditions",
          description: "Temporary fence rental",
          unitCost: 5,
          totalCost: 500,
        }),
      ],
    });

    const enriched = attachProcurementScheduleAnalysis(estimate, {
      referenceDate: "2026-01-20",
    });

    expect(enriched.procurementScheduleAnalysis).toBeTruthy();
    const steel = enriched.lineItems.find((item) => item.id === "steel");
    expect(steel?.procurementScheduleImpact).toBeTruthy();
    expect(steel?.isLongLead).toBe(true);
    expect(steel?.procurementClass).toBe("material");

    const tempFence = enriched.lineItems.find((item) => item.id === "temp-fence");
    expect(tempFence?.procurementScheduleImpact).toBeUndefined();
  });
});
