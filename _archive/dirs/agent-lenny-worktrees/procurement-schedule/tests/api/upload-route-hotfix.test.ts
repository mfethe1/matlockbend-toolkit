import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockPersistUpload = vi.fn();
const mockExtractFromDocument = vi.fn();
const mockMergeExtractionResults = vi.fn();
const mockGenerateEstimate = vi.fn();
const mockPersistEstimate = vi.fn();
const mockLogUploadEvent = vi.fn();
const mockGetUsageActorSnapshot = vi.fn();
const mockLogUsageEvent = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

vi.mock("@/lib/upload-storage", () => ({
  persistUpload: (...args: unknown[]) => mockPersistUpload(...args),
}));

vi.mock("@/lib/extraction", () => ({
  extractFromDocument: (...args: unknown[]) => mockExtractFromDocument(...args),
  mergeExtractionResults: (...args: unknown[]) => mockMergeExtractionResults(...args),
}));

vi.mock("@/lib/estimate-engine", () => ({
  generateEstimate: (...args: unknown[]) => mockGenerateEstimate(...args),
}));

vi.mock("@/lib/estimate-storage", () => ({
  persistEstimate: (...args: unknown[]) => mockPersistEstimate(...args),
}));

vi.mock("@/lib/upload-audit", () => ({
  logUploadEvent: (...args: unknown[]) => mockLogUploadEvent(...args),
  redactEmail: (value: string | null) => value,
  redactFileName: (value: string) => value,
}));

vi.mock("@/lib/r2-storage", () => ({
  getR2ObjectBuffer: vi.fn(),
  isR2Configured: vi.fn(() => false),
}));

vi.mock("@/lib/usage-audit", () => ({
  getUsageActorSnapshot: (...args: unknown[]) => mockGetUsageActorSnapshot(...args),
  logUsageEvent: (...args: unknown[]) => mockLogUsageEvent(...args),
}));

describe("POST /api/upload hotfix", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-1", email: "u@example.com" } }, error: null });
    mockPersistUpload.mockResolvedValue({ provider: "local", path: "uploads/test.pdf" });
    mockExtractFromDocument.mockResolvedValue({ rooms: [{ name: "test", area_sf: 100 }], materials_noted: [], overall_dimensions: "test", specs: [] });
    mockMergeExtractionResults.mockReturnValue({ rooms: [{ name: "test", area_sf: 100 }], materials_noted: [], overall_dimensions: "test", specs: [] });
    mockGenerateEstimate.mockReturnValue({ id: "est-1", projectName: "Test", lineItems: [], rooms: [{ name: "test", area_sf: 100 }], subtotal: 0, markup: 20, total: 0, confidence: 0, lowRange: 0, highRange: 0, createdAt: new Date().toISOString(), status: "review", blueprintUrl: "" });
    mockPersistEstimate.mockResolvedValue(true);
    mockLogUploadEvent.mockResolvedValue(undefined);
    mockGetUsageActorSnapshot.mockResolvedValue({
      userId: "user-1",
      userEmail: "u@example.com",
      subscriptionTier: "free",
      subscriptionStatus: "inactive",
      paymentStatus: "free_with_credits",
      credits: 1,
    });
    mockLogUsageEvent.mockResolvedValue(undefined);
  });

  it("accepts singular 'file' form field and returns success payload", async () => {
    const { POST } = await import("../../src/app/api/upload/route");

    const form = new FormData();
    form.append("file", new File(["small"], "small.pdf", { type: "application/pdf" }));

    const req = new NextRequest("http://localhost/api/upload", { method: "POST", body: form });
    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(200);
    expect(body.estimateId).toBe("est-1");
    expect(body.correlationId).toBeTruthy();
    expect(mockPersistUpload).toHaveBeenCalledTimes(1);
    expect(mockLogUsageEvent).toHaveBeenCalledWith(expect.objectContaining({
      route: "/api/upload",
      eventName: "estimate_generated_from_upload",
      statusCode: 200,
      success: true,
      estimateId: "est-1",
      rawInput: expect.objectContaining({ serverFileCount: 1 }),
      uploadRefs: [expect.objectContaining({ fileName: "small.pdf" })],
      generatedOutput: expect.objectContaining({ documentsProcessed: 1, projectName: "Test" }),
    }));
  });

  it("accepts bracketed 'files[]' form field used by some mobile/web forms", async () => {
    const { POST } = await import("../../src/app/api/upload/route");

    const form = new FormData();
    form.append("files[]", new File(["tiny-pdf"], "tiny.pdf", { type: "application/pdf" }));

    const req = new NextRequest("http://localhost/api/upload", { method: "POST", body: form });
    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(200);
    expect(body.estimateId).toBe("est-1");
    expect(body.correlationId).toBeTruthy();
    expect(mockPersistUpload).toHaveBeenCalledTimes(1);
  });

  it("maps unexpected errors to structured internal error without leaking internals", async () => {
    mockGenerateEstimate.mockImplementation(() => {
      throw new Error("db password leaked: should-not-leak");
    });

    const { POST } = await import("../../src/app/api/upload/route");

    const form = new FormData();
    form.append("files", new File(["small"], "small.pdf", { type: "application/pdf" }));

    const req = new NextRequest("http://localhost/api/upload", { method: "POST", body: form });
    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(500);
    expect(body.code).toBe("UPLOAD_INTERNAL_ERROR");
    expect(body.error).toContain("temporary server error");
    expect(body.error).not.toContain("should-not-leak");
    expect(body.correlationId).toBeTruthy();
  });

  it("always returns JSON from catch-all when auth provider throws", async () => {
    mockGetUser.mockRejectedValue(new Error("auth provider exploded"));

    const { POST } = await import("../../src/app/api/upload/route");

    const form = new FormData();
    form.append("files", new File(["small"], "small.pdf", { type: "application/pdf" }));

    const req = new NextRequest("http://localhost/api/upload", { method: "POST", body: form });
    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(500);
    expect(res.headers.get("content-type")).toContain("application/json");
    expect(body.code).toBe("UPLOAD_INTERNAL_ERROR");
    expect(body.correlationId).toBeTruthy();
  });
});
