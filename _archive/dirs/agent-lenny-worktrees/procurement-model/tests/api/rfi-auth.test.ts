import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

describe("RFI routes auth", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-1" } }, error: null });
  });

  it("POST /api/rfi returns 401 when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null }, error: null });
    const { POST } = await import("../../src/app/api/rfi/route");

    const req = new NextRequest("http://localhost:3000/api/rfi", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        conflict_type: "SPEC_CONTRADICTION",
        item_description: "Concrete",
        blueprint_ref: "S1",
        spec_ref: "03 30 00",
        project_name: "Test Project",
      }),
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
  });

  it("POST /api/rfi-draft returns 401 when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null }, error: null });
    const { POST } = await import("../../src/app/api/rfi-draft/route");

    const req = new NextRequest("http://localhost:3000/api/rfi-draft", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ projectName: "Test", conflicts: [] }),
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
  });

  it("POST /api/rfi-draft still works for authenticated users", async () => {
    const { POST } = await import("../../src/app/api/rfi-draft/route");

    const req = new NextRequest("http://localhost:3000/api/rfi-draft", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ projectName: "Test", conflicts: [] }),
    });

    const res = await POST(req);
    expect(res.status).toBe(200);
    const payload = await res.json();
    expect(payload.draft).toContain("Subject: RFI");
  });
});
