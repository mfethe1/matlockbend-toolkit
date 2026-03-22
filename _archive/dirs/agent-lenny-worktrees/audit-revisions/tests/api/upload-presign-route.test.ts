import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockIsR2Configured = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

vi.mock("@/lib/r2-storage", () => ({
  isR2Configured: () => mockIsR2Configured(),
  getR2PresignedUploadUrl: vi.fn(),
}));

describe("POST /api/upload/presign error envelope", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("returns machine code + correlation id for unauthorized requests", async () => {
    mockGetUser.mockResolvedValue({ data: { user: null }, error: null });
    mockIsR2Configured.mockReturnValue(true);

    const { POST } = await import("../../src/app/api/upload/presign/route");

    const req = new NextRequest("http://localhost/api/upload/presign", {
      method: "POST",
      body: JSON.stringify({ fileName: "a.pdf", fileSize: 1234, mimeType: "application/pdf" }),
      headers: { "content-type": "application/json" },
    });

    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(401);
    expect(body.code).toBe("UPLOAD_UNAUTHORIZED");
    expect(body.correlationId).toBeTruthy();
  });
});
