import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

describe("RFI generate + voice estimate auth", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-1" } }, error: null });
  });

  it("POST /api/rfi/generate returns 401 when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null }, error: null });
    const { POST } = await import("../../src/app/api/rfi/generate/route");

    const req = new NextRequest("http://localhost:3000/api/rfi/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        projectName: "Test Project",
        conflicts: [
          {
            type: "spec_mismatch",
            field: "Concrete PSI",
            docA: { name: "A1", value: "3000 PSI" },
            docB: { name: "Spec", value: "4000 PSI" },
          },
        ],
      }),
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
  });

  it("POST /api/rfi/generate works when authenticated", async () => {
    const { POST } = await import("../../src/app/api/rfi/generate/route");

    const req = new NextRequest("http://localhost:3000/api/rfi/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        projectName: "Test Project",
        conflicts: [
          {
            type: "spec_mismatch",
            field: "Concrete PSI",
            docA: { name: "A1", value: "3000 PSI" },
            docB: { name: "Spec", value: "4000 PSI" },
          },
        ],
      }),
    });

    const res = await POST(req);
    expect(res.status).toBe(200);
    const payload = await res.json();
    expect(payload.rfiNumber).toMatch(/^RFI-\d{4}-\d{4}$/);
  });

  it("POST /api/voice-estimate returns 401 when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null }, error: null });
    const { POST } = await import("../../src/app/api/voice-estimate/route");

    const req = new NextRequest("http://localhost:3000/api/voice-estimate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: "small tenant improvement", location: "Indy" }),
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
    const payload = await res.json();
    expect(payload.error).toBe("Unauthorized");
  });
});
