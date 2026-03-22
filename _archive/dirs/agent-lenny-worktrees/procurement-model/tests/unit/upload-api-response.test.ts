import { describe, expect, it } from "vitest";
import { readUploadApiResponseSafe, toActionableUploadError } from "@/lib/upload-api-response";

describe("upload client response safety", () => {
  it("handles non-JSON HTML response without throwing parse errors", async () => {
    const response = new Response("<!DOCTYPE html><html><body>timeout</body></html>", {
      status: 524,
      headers: {
        "content-type": "text/html; charset=utf-8",
      },
    });

    const payload = await readUploadApiResponseSafe(response);

    expect(payload?.code).toBe("UPLOAD_NON_JSON_RESPONSE");
    expect(payload?.status).toBe(524);
    expect(payload?.message).toBe("Upload timed out. Try a smaller file or check your connection.");

    const actionable = toActionableUploadError(payload, response.status);
    expect(actionable).toContain("Reference: HTTP 524");
  });
});
