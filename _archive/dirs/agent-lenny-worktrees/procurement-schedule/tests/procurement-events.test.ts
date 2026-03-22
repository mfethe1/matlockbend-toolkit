import { describe, expect, it, vi } from "vitest";
import type { ProcurementScheduleAnalysis } from "@/types/estimate";
import {
  PROCUREMENT_SCHEDULE_ANALYZED_SUBJECT,
  createProcurementScheduleAnalyzedEvent,
  publishProcurementScheduleAnalyzedEvent,
} from "@/lib/procurement/events";

const analysisFixture: ProcurementScheduleAnalysis = {
  generatedAt: "2026-03-11T00:00:00.000Z",
  referenceDate: "2026-03-11",
  projectTimeline: {
    startDate: "2026-04-01",
    endDate: "2026-10-01",
    durationDays: 183,
    assumedStartDate: false,
    assumedEndDate: false,
  },
  thresholds: {
    longLeadThresholdDays: 45,
    defaultProjectDurationDays: 120,
  },
  analyzedItems: [
    {
      lineItemId: "li-1",
      category: "Electrical",
      description: "Main switchgear",
      procurementClass: "equipment",
      ruleId: "switchgear-and-power-equipment",
      isLongLead: true,
      fabricationDurationDays: 140,
      shippingDurationDays: 28,
      totalLeadDurationDays: 168,
      neededOnSiteBy: "2026-05-10",
      mustReleaseBy: "2025-11-20",
      approvalDeadline: "2025-11-06",
      floatDays: -20,
      scheduleCriticality: "critical",
      impactSummary: "Critical item",
      recommendedActions: ["Issue early release"],
      assumptionsApplied: ["Rule defaults"],
    },
  ],
  longLeadItems: [],
  impactSummary: "Summary",
  recommendedActions: ["Action"],
  assumptions: ["Assumption"],
};
analysisFixture.longLeadItems = [...analysisFixture.analyzedItems];

describe("procurement schedule events", () => {
  it("builds a typed event payload", () => {
    const payload = createProcurementScheduleAnalyzedEvent(
      { id: "est-1", projectName: "Project A" },
      analysisFixture
    );

    expect(payload.eventType).toBe("procurement.schedule_impact.analyzed");
    expect(payload.estimateId).toBe("est-1");
    expect(payload.longLeadCount).toBe(1);
    expect(payload.items[0].lineItemId).toBe("li-1");
  });

  it("returns a no-op result when no publisher is configured", async () => {
    const result = await publishProcurementScheduleAnalyzedEvent({
      estimate: { id: "est-1", projectName: "Project A" },
      analysis: analysisFixture,
    });

    expect(result.published).toBe(false);
    expect(result.reason).toBe("NO_PUBLISHER_CONFIGURED");
    expect(result.subject).toBe(PROCUREMENT_SCHEDULE_ANALYZED_SUBJECT);
  });

  it("publishes through a NATS-compatible interface when provided", async () => {
    const publish = vi.fn(async () => undefined);
    const result = await publishProcurementScheduleAnalyzedEvent({
      estimate: { id: "est-1", projectName: "Project A" },
      analysis: analysisFixture,
      publisher: { publish },
    });

    expect(result.published).toBe(true);
    expect(publish).toHaveBeenCalledOnce();
    expect(publish).toHaveBeenCalledWith(
      PROCUREMENT_SCHEDULE_ANALYZED_SUBJECT,
      expect.objectContaining({ estimateId: "est-1", eventType: "procurement.schedule_impact.analyzed" })
    );
  });
});
