import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockSingle = vi.fn();
const mockEq = vi.fn(() => ({ single: mockSingle }));
const mockSelect = vi.fn(() => ({ eq: mockEq }));
const mockFrom = vi.fn(() => ({ select: mockSelect }));

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({ auth: { getUser: mockGetUser } })),
}));

vi.mock("@/lib/db", () => ({
  adminDb: {
    from: mockFrom,
  },
}));

describe("share allowed_view enforcement", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: null }, error: null });
  });

  it("blocks forced contractor escalation on /api/estimate/:id for subcontractor tokens", async () => {
    mockSingle.mockResolvedValueOnce({
      data: {
        id: "est-1",
        share_token: "tok-sub",
        allowed_view: "subcontractor",
        data: { lineItems: [{ description: "Demo", unitCost: 100, totalCost: 500 }] },
      },
      error: null,
    });

    const { GET } = await import("../../src/app/api/estimate/[id]/route");
    const req = new NextRequest("http://localhost:3000/api/estimate/tok-sub?view=contractor", {
      headers: { "x-share-token": "tok-sub", "x-view-intent": "contractor" },
    });

    const res = await GET(req, { params: Promise.resolve({ id: "tok-sub" }) });
    expect(res.status).toBe(403);
    const body = await res.json();
    expect(body.allowedView).toBe("subcontractor");
  });

  it("returns sanitized subcontractor payload for allowed subcontractor view", async () => {
    mockSingle.mockResolvedValueOnce({
      data: {
        id: "est-1",
        share_token: "tok-sub",
        allowed_view: "subcontractor",
        data: { lineItems: [{ description: "Demo", unitCost: 100, totalCost: 500 }], subtotal: 500, total: 600 },
      },
      error: null,
    });

    const { GET } = await import("../../src/app/api/estimate/[id]/route");
    const req = new NextRequest("http://localhost:3000/api/estimate/tok-sub?view=subcontractor", {
      headers: { "x-share-token": "tok-sub", "x-view-intent": "subcontractor" },
    });

    const res = await GET(req, { params: Promise.resolve({ id: "tok-sub" }) });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.effectiveView).toBe("subcontractor");
    expect(body.estimate.data.lineItems[0].unitCost).toBe(0);
    expect(body.estimate.data.lineItems[0].totalCost).toBe(0);
  });
});
