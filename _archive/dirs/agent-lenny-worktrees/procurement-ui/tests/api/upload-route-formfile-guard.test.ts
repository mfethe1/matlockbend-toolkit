import { beforeEach, describe, expect, it, vi } from "vitest";

const mockGetUser = vi.fn();
const mockExtractFromDocument = vi.fn();
const mockMergeExtractionResults = vi.fn();
const mockGenerateEstimate = vi.fn();
const mockPersistUpload = vi.fn();
const mockLogUploadEvent = vi.fn();
const mockPersistEstimate = vi.fn();
const mockRunPostEstimationPipeline = vi.fn();
const mockGetR2Object = vi.fn();
const mockGetUsageActorSnapshot = vi.fn();
const mockLogUsageEvent = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: {
      getUser: mockGetUser,
    },
  })),
}));

vi.mock("@/lib/extraction", () => ({
  extractFromDocument: (...args: unknown[]) => mockExtractFromDocument(...args),
  mergeExtractionResults: (...args: unknown[]) => mockMergeExtractionResults(...args),
}));

vi.mock("@/lib/estimate-engine", () => ({
  generateEstimate: (...args: unknown[]) => mockGenerateEstimate(...args),
}));

vi.mock("@/lib/upload-storage", () => ({
  persistUpload: (...args: unknown[]) => mockPersistUpload(...args),
}));

vi.mock("@/lib/upload-audit", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/upload-audit")>();
  return {
    ...actual,
    logUploadEvent: (...args: unknown[]) => mockLogUploadEvent(...args),
  };
});

vi.mock("@/lib/estimate-storage", () => ({
  persistEstimate: (...args: unknown[]) => mockPersistEstimate(...args),
}));

vi.mock("@/lib/estimation-pipeline", () => ({
  runPostEstimationPipeline: (...args: unknown[]) => mockRunPostEstimationPipeline(...args),
}));

vi.mock("@/lib/r2-storage", () => ({
  getR2Object: (...args: unknown[]) => mockGetR2Object(...args),
}));

vi.mock("@/lib/usage-audit", () => ({
  getUsageActorSnapshot: (...args: unknown[]) => mockGetUsageActorSnapshot(...args),
  logUsageEvent: (...args: unknown[]) => mockLogUsageEvent(...args),
}));

describe("POST /api/upload form-file runtime guard", () => {
  beforeEach(() => {
    vi.clearAllMocks();

    mockGetUser.mockResolvedValue({
      data: { user: { id: "user-1", email: "admin@buildbid.app" } },
      error: null,
    });

    mockPersistUpload.mockResolvedValue({ provider: "local", path: "/tmp/mock" });
    mockExtractFromDocument.mockResolvedValue({ project_domain: "residential" });
    mockMergeExtractionResults.mockReturnValue({ project_domain: "residential", rooms: [{ name: "test", area_sf: 100 }] });

    mockGenerateEstimate.mockReturnValue({
      id: "est-1",
      projectName: "Test Project",
      lineItems: [
        { description: "Line", quantity: 1, unit: "ea", unitCost: 100, totalCost: 100 },
      ],
    });

    mockRunPostEstimationPipeline.mockImplementation(async (rawEstimate: any) => ({
      estimate: rawEstimate,
      artifacts: null,
    }));

    mockPersistEstimate.mockResolvedValue(true);
    mockLogUploadEvent.mockResolvedValue(undefined);
    mockGetUsageActorSnapshot.mockResolvedValue({
      userId: "user-1",
      userEmail: "admin@buildbid.app",
      subscriptionTier: "free",
      subscriptionStatus: "inactive",
      paymentStatus: "free_with_credits",
      credits: 1,
    });
    mockLogUsageEvent.mockResolvedValue(undefined);

    mockGetR2Object.mockResolvedValue({
      bytes: Buffer.from("pdf bytes"),
      contentType: "application/pdf",
      sizeBytes: 9,
    });
  });

  it("processes multipart file upload without relying on global File", async () => {
    const { POST } = await import("@/app/api/upload/route");

    const formData = new FormData();
    formData.append("files", new Blob(["dummy"], { type: "application/pdf" }), "plan.pdf");

    const req = new Request("http://localhost/api/upload", {
      method: "POST",
      body: formData,
    });

    const res = await POST(req as any);
    const json = await res.json();

    expect(res.status).toBe(200);
    expect(json.status).toBe("complete");
    expect(json.documentsProcessed).toBe(1);
  });

  // directUploads path is covered in integration tests against real R2 wiring.
});
