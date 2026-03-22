import { describe, expect, it, vi } from "vitest";

const mockRequireEstimateAccess = vi.fn();
const mockIsEstimateApproved = vi.fn();

vi.mock("@/lib/auth-utils", () => ({
  requireEstimateAccess: mockRequireEstimateAccess,
  normalizeEstimateView: vi.fn((view: string) => view),
}));

vi.mock("@/lib/estimate-governance", () => ({
  isEstimateApproved: mockIsEstimateApproved,
}));

describe("export guard + immutable ledger migration", () => {
  it("denies export when estimate lacks persisted approval", async () => {
    mockRequireEstimateAccess.mockResolvedValue({
      authorized: true,
      data: { project_name: "Test", data: { lineItems: [] } },
    });
    mockIsEstimateApproved.mockResolvedValue(false);

    const { GET } = await import("../../src/app/api/estimate/[id]/export/route");
    const req = new Request("http://localhost:3000/api/estimate/est-1/export?format=json") as any;
    const res = await GET(req, { params: Promise.resolve({ id: "est-1" }) });

    expect(res.status).toBe(403);
  });

  it("migration enforces append-only estimate_change_events", async () => {
    const fs = await import("node:fs/promises");
    const path = await import("node:path");

    const migration = await fs.readFile(
      path.resolve(process.cwd(), "supabase/migrations/20260305124500_estimate_approvals_and_change_ledger.sql"),
      "utf8"
    );

    expect(migration).toContain("estimate_change_events_no_update");
    expect(migration).toContain("estimate_change_events_no_delete");
    expect(migration).toContain("append-only");
  });
});
