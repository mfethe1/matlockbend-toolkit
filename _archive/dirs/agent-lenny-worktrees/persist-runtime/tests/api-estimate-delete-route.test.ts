import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const maybeSingleMock = vi.fn();
const selectMock = vi.fn(() => ({ maybeSingle: maybeSingleMock }));
const eq2Mock = vi.fn(() => ({ select: selectMock }));
const eq1Mock = vi.fn(() => ({ eq: eq2Mock }));
const deleteMock = vi.fn(() => ({ eq: eq1Mock }));
const getUserMock = vi.fn();

vi.mock("@/lib/db", () => ({
  adminDb: {
    from: vi.fn(() => ({
      delete: deleteMock,
    })),
  },
}));

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: {
      getUser: getUserMock,
    },
  })),
}));

describe("DELETE /api/estimate/[id]", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("deletes an owned estimate", async () => {
    getUserMock.mockResolvedValueOnce({ data: { user: { id: "user-1" } }, error: null });
    maybeSingleMock.mockResolvedValueOnce({ data: { id: "estimate-1" }, error: null });

    const { DELETE } = await import("../src/app/api/estimate/[id]/route");
    const req = new NextRequest("http://localhost:3000/api/estimate/estimate-1", { method: "DELETE" });

    const res = await DELETE(req, { params: Promise.resolve({ id: "estimate-1" }) });
    const json = await res.json();

    expect(res.status).toBe(200);
    expect(json.success).toBe(true);
    expect(eq1Mock).toHaveBeenCalledWith("id", "estimate-1");
    expect(eq2Mock).toHaveBeenCalledWith("user_id", "user-1");
  });
});
