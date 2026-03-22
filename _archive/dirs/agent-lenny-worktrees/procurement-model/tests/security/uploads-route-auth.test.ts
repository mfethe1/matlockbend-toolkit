import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(),
}));

vi.mock("@/lib/upload-events", () => ({
  getUploadEvents: vi.fn(() => [
    {
      id: "evt-1",
      fileName: "plan.pdf",
      fileType: "application/pdf",
      fileSize: 1024,
      estimateId: "est-1",
      uploadedAt: "2026-03-05T00:00:00.000Z",
      ip: "10.0.0.1",
    },
  ]),
}));

import { GET } from "@/app/api/uploads/route";
import { createClient } from "@/utils/supabase/server";

describe("GET /api/uploads", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    delete process.env.ADMIN_EMAILS;
    delete process.env.UPLOAD_METRICS_ADMIN_EMAILS;
    delete process.env.ADMIN_USER_IDS;
    delete process.env.UPLOAD_METRICS_ADMIN_USER_IDS;
  });

  it("returns 401 when unauthenticated", async () => {
    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: null }, error: new Error("no session") }) },
    } as any);

    const res = await GET();
    expect(res.status).toBe(401);
  });

  it("returns 403 for authenticated non-admin", async () => {
    process.env.ADMIN_EMAILS = "admin@buildbid.app";

    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: "u1", email: "user@buildbid.app" } }, error: null }) },
    } as any);

    const res = await GET();
    expect(res.status).toBe(403);
  });

  it("returns redacted payload for allowlisted admin", async () => {
    process.env.UPLOAD_METRICS_ADMIN_EMAILS = "admin@buildbid.app";

    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: "u-admin", email: "admin@buildbid.app" } }, error: null }) },
    } as any);

    const res = await GET();
    const json = await res.json();

    expect(res.status).toBe(200);
    expect(json.uploads).toHaveLength(1);
    expect(json.uploads[0].ip).toBeUndefined();
    expect(json.uploads[0].fileName).toBe("plan.pdf");
  });
});
