import { beforeEach, describe, expect, it, vi } from "vitest";

const mockGetUser = vi.fn();
const mockRequireEstimateAccess = vi.fn();
const mockRecordEstimateApproval = vi.fn();
const mockAppendEstimateChangeEvent = vi.fn();
const mockGetEstimateApproval = vi.fn();
const mockListEstimateChangeEvents = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({ auth: { getUser: mockGetUser } })),
}));

vi.mock("@/lib/auth-utils", () => ({
  requireEstimateAccess: mockRequireEstimateAccess,
}));

vi.mock("@/lib/estimate-governance", () => ({
  recordEstimateApproval: mockRecordEstimateApproval,
  appendEstimateChangeEvent: mockAppendEstimateChangeEvent,
  getEstimateApproval: mockGetEstimateApproval,
  listEstimateChangeEvents: mockListEstimateChangeEvents,
}));

describe("/api/estimate/[id]/approval", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("persists approval and returns success", async () => {
    mockGetUser.mockResolvedValue({ data: { user: { id: "u-1" } }, error: null });
    mockRequireEstimateAccess.mockResolvedValue({ authorized: true, data: { id: "est-1" } });
    mockRecordEstimateApproval.mockResolvedValue({ ok: true, data: { estimate_id: "est-1", approved_at: "2026-03-05T00:00:00Z" } });

    const { POST } = await import("../../src/app/api/estimate/[id]/approval/route");
    const req = new Request("http://localhost:3000/api/estimate/est-1/approval", {
      method: "POST",
      body: JSON.stringify({ reason: "all checks done" }),
      headers: { "content-type": "application/json" },
    }) as any;

    const res = await POST(req, { params: Promise.resolve({ id: "est-1" }) });
    expect(res.status).toBe(200);
    expect(mockRecordEstimateApproval).toHaveBeenCalled();
    expect(mockAppendEstimateChangeEvent).toHaveBeenCalled();
  });
});
