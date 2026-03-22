import { describe, it, expect, vi, beforeEach } from "vitest";
import { POST } from "@/app/api/3d/generate/route";
import { NextRequest } from "next/server";

vi.mock("@/utils/supabase/server", () => {
  return {
    createClient: vi.fn().mockResolvedValue({
      auth: {
        getUser: vi.fn().mockResolvedValue({
          data: { user: null },
          error: new Error("Unauthorized"),
        }),
      },
    }),
  };
});

describe("POST /api/3d/generate", () => {
  it("returns 401 when unauthenticated", async () => {
    const req = new NextRequest("http://localhost/api/3d/generate", {
      method: "POST",
      body: JSON.stringify({ imageBase64: "test" }),
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
    
    const data = await res.json();
    expect(data.error).toBe("Unauthorized");
  });
});
