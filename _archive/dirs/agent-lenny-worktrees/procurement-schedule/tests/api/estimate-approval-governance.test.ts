import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockSingle = vi.fn();
const mockSelectEqUser = vi.fn(() => ({ single: mockSingle }));
const mockSelectEqId = vi.fn(() => ({ eq: mockSelectEqUser }));
const mockSelect = vi.fn(() => ({ eq: mockSelectEqId }));
const mockFrom = vi.fn(() => ({ select: mockSelect }));

const mockPersistEstimateRevisioned = vi.fn();
const mockIsEstimateApproved = vi.fn();
const mockSummarizeLineItemDiff = vi.fn(() => ({ added: 0, updated: 0, removed: 0, total: 0 }));
const mockSummarizeMarkupDiff = vi.fn(() => null);
const mockAppendEstimateChangeEvent = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

vi.mock("@/lib/db", () => ({
  adminDb: {
    from: mockFrom,
  },
}));

vi.mock("@/lib/estimate-storage", () => ({
  persistEstimateRevisioned: mockPersistEstimateRevisioned,
}));

vi.mock("@/lib/agent/review-council", () => ({
  runReviewCouncil: vi.fn(),
  persistCouncilReport: vi.fn(),
}));

vi.mock("@/lib/estimate-governance", () => ({
  isEstimateApproved: mockIsEstimateApproved,
  summarizeLineItemDiff: mockSummarizeLineItemDiff,
  summarizeMarkupDiff: mockSummarizeMarkupDiff,
  appendEstimateChangeEvent: mockAppendEstimateChangeEvent,
}));

describe("estimate finalize guard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-1" } }, error: null });
    mockSingle.mockResolvedValue({ data: { id: "est-1", status: "review", data: {} }, error: null });
    mockPersistEstimateRevisioned.mockResolvedValue({ ok: true, conflict: false, revision: 1 });
  });

  it("blocks finalize when persisted approval is missing", async () => {
    mockIsEstimateApproved.mockResolvedValue(false);
    const { POST } = await import("../../src/app/api/estimate/[id]/route");

    const req = new NextRequest("http://localhost:3000/api/estimate/est-1", {
      method: "POST",
      body: JSON.stringify({ estimate: { id: "est-1", status: "finalized", lineItems: [] } }),
      headers: { "content-type": "application/json" },
    });

    const res = await POST(req, { params: Promise.resolve({ id: "est-1" }) });
    expect(res.status).toBe(403);
    expect(mockPersistEstimateRevisioned).not.toHaveBeenCalled();
  });
});
