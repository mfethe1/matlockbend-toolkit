import { describe, it, expect } from "vitest";
import { POST } from "@/app/api/vision/floorplan/route";

describe("POST /api/vision/floorplan content-type guard", () => {
  it("returns 415 for non-form content type", async () => {
    const req = new Request("http://localhost/api/vision/floorplan", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({}),
    });

    const res = await POST(req as any);
    const body = await res.json();

    expect(res.status).toBe(415);
    expect(body.error).toMatch(/unsupported content type/i);
  });
});
