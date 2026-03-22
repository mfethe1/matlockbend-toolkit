import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockSingle = vi.fn();
const mockSelectEq = vi.fn(() => ({ single: mockSingle }));
const mockSelect = vi.fn(() => ({ eq: mockSelectEq }));
const mockUpdateEq = vi.fn(() => ({ error: null }));
const mockUpdate = vi.fn(() => ({ eq: mockUpdateEq }));
const mockFrom = vi.fn(() => ({ select: mockSelect, update: mockUpdate }));

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
    from: mockFrom,
  })),
}));

describe("/api/share/[estimateId] ownership", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "owner-1" } }, error: null });
  });

  it("returns 404 for non-owner", async () => {
    mockSingle.mockResolvedValueOnce({ data: { id: "est-1", user_id: "owner-2" }, error: null });
    const { POST } = await import("../../src/app/api/share/[estimateId]/route");

    const req = new NextRequest("http://localhost:3000/api/share/est-1", { method: "POST" });
    const res = await POST(req, { params: Promise.resolve({ estimateId: "est-1" }) });

    expect(res.status).toBe(404);
  });

  it("allows owner", async () => {
    mockSingle.mockResolvedValueOnce({ data: { id: "est-1", user_id: "owner-1" }, error: null });
    const { POST } = await import("../../src/app/api/share/[estimateId]/route");

    const req = new NextRequest("http://localhost:3000/api/share/est-1", { method: "POST" });
    const res = await POST(req, { params: Promise.resolve({ estimateId: "est-1" }) });

    expect(res.status).toBe(200);
    const payload = await res.json();
    expect(payload.token).toBeTruthy();
  });
});
