import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Estimate } from "@/types/estimate";

vi.mock("@/lib/db", () => ({
  adminDb: null,
}));

import { estimatesStore } from "@/lib/estimates-store";
import { getPersistedEstimate, persistEstimateRevisioned } from "@/lib/estimate-storage";

function buildEstimate(id: string): Estimate {
  return {
    id,
    projectName: "Revision Test",
    createdAt: "2026-03-11T00:00:00.000Z",
    status: "review",
    rooms: [],
    lineItems: [],
    subtotal: 100,
    markup: 20,
    total: 120,
    confidence: 0.9,
    lowRange: 110,
    highRange: 130,
    blueprintUrl: "",
  };
}

describe("persistEstimateRevisioned (memory fallback)", () => {
  beforeEach(() => {
    estimatesStore.clear();
  });

  it("assigns revision 1 on initial save and stores non-durable metadata", async () => {
    const estimate = buildEstimate("est-rev-1");

    const result = await persistEstimateRevisioned(estimate, "demo-user");

    expect(result.ok).toBe(true);
    expect(result.conflict).toBe(false);
    expect(result.durable).toBe(false);
    expect(result.revision).toBe(1);

    const persisted = await getPersistedEstimate("est-rev-1");
    expect(persisted?.revision).toBe(1);
  });

  it("rejects stale expected revision and allows matching revision", async () => {
    const estimate = buildEstimate("est-rev-2");
    await persistEstimateRevisioned(estimate, "demo-user");

    const staleWrite = await persistEstimateRevisioned(
      { ...estimate, total: 999 },
      "demo-user",
      { expectedRevision: 0 }
    );

    expect(staleWrite.ok).toBe(false);
    expect(staleWrite.conflict).toBe(true);
    expect(staleWrite.currentRevision).toBe(1);

    const matchingWrite = await persistEstimateRevisioned(
      { ...estimate, total: 140 },
      "demo-user",
      { expectedRevision: 1 }
    );

    expect(matchingWrite.ok).toBe(true);
    expect(matchingWrite.conflict).toBe(false);
    expect(matchingWrite.revision).toBe(2);

    const persisted = await getPersistedEstimate("est-rev-2");
    expect(persisted?.revision).toBe(2);
    expect(persisted?.total).toBe(140);
  });
});
