import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/db", () => ({
  adminDb: null,
}));

import {
  appendEstimateAgentEvent,
  listEstimateAgentEvents,
  resetEstimateAgentEventsForTests,
} from "@/lib/estimate-agent-events";

describe("estimate agent events ledger (memory fallback)", () => {
  beforeEach(() => {
    resetEstimateAgentEventsForTests();
  });

  it("records append-only events in reverse chronological order", async () => {
    const first = await appendEstimateAgentEvent({
      estimateId: "est-ledger-1",
      actorUserId: "demo-user",
      source: "agent.tool.save_estimate",
      eventType: "estimate.agent.saved",
      expectedRevision: 0,
      resultingRevision: 1,
      mutationSummary: { total: 1000 },
    });

    const second = await appendEstimateAgentEvent({
      estimateId: "est-ledger-1",
      actorUserId: "3fdbf9cc-ef98-4f65-80cb-79b4f8937f40",
      source: "api.agent",
      eventType: "estimate.agent.turn_saved",
      expectedRevision: 1,
      resultingRevision: 2,
      toolCalls: [{ tool: "edit_line_item" }],
    });

    expect(first.ok).toBe(true);
    expect(first.durable).toBe(false);
    expect(second.ok).toBe(true);

    const events = await listEstimateAgentEvents("est-ledger-1");
    expect(events).toHaveLength(2);
    expect(events[0].event_type).toBe("estimate.agent.turn_saved");
    expect(events[0].expected_revision).toBe(1);
    expect(events[1].event_type).toBe("estimate.agent.saved");
    expect(events[1].actor_user_id).toBeNull();
  });
});
