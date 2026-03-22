import { afterAll, beforeEach, describe, expect, it, vi } from "vitest";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { NextRequest } from "next/server";

const REPORT_DIR = join(process.cwd(), "reports", "upload-reliability");
const REPORT_JSON = join(REPORT_DIR, "latest.json");
const REPORT_MD = join(REPORT_DIR, "latest.md");

const FIXED_NOW = "2026-03-06T13:45:00.000Z";

const mockGetUser = vi.fn();
const mockExtractFromDocument = vi.fn();
const mockMergeExtractionResults = vi.fn();
const mockGenerateEstimate = vi.fn();
const mockPersistUpload = vi.fn();
const mockLogUploadEvent = vi.fn();
const mockPersistEstimate = vi.fn();
const mockGetR2ObjectBuffer = vi.fn();
const mockIsR2Configured = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

vi.mock("@/lib/extraction", () => ({
  extractFromDocument: mockExtractFromDocument,
  mergeExtractionResults: mockMergeExtractionResults,
}));

vi.mock("@/lib/estimate-engine", () => ({
  generateEstimate: mockGenerateEstimate,
}));

vi.mock("@/lib/upload-storage", () => ({
  persistUpload: mockPersistUpload,
}));

vi.mock("@/lib/upload-audit", () => ({
  logUploadEvent: mockLogUploadEvent,
  redactEmail: (email: string | null) => email ?? "unknown",
  redactFileName: (name: string) => name,
}));

vi.mock("@/lib/estimate-storage", () => ({
  persistEstimate: mockPersistEstimate,
}));

vi.mock("@/lib/r2-storage", () => ({
  getR2ObjectBuffer: mockGetR2ObjectBuffer,
  isR2Configured: mockIsR2Configured,
}));

type GauntletCaseRecord = {
  id: string;
  category: "tiny" | "small" | "medium" | "large-direct" | "mobile-constraints";
  status: "pass" | "fail";
  notes: string;
};

const caseRecords: GauntletCaseRecord[] = [];

function markCase(record: GauntletCaseRecord) {
  caseRecords.push(record);
}

function fileOfSize(name: string, bytes: number, type = "application/pdf") {
  return new File([Buffer.alloc(bytes, 1)], name, { type });
}

function buildEstimate() {
  return {
    id: "est-gauntlet-001",
    projectName: "Gauntlet Project",
    lineItems: [{ description: "Concrete", quantity: 10, unitCost: 120 }],
    rooms: [{ name: "Main", area: 1200 }],
    subtotal: 1200,
    total: 1440,
    confidence: 0.91,
  };
}

beforeEach(() => {
  vi.clearAllMocks();

  mockGetUser.mockResolvedValue({ data: { user: { id: "user-1", email: "qa@buildbid.app" } }, error: null });

  mockPersistUpload.mockImplementation(async ({ uploadId, fileName, userId }: { uploadId: string; fileName: string; userId: string }) => ({
    provider: "local",
    path: `${userId}/${uploadId}-${fileName}`,
  }));

  mockExtractFromDocument.mockImplementation(async (_b64: string, _mime: string, fileName: string) => ({
    source: fileName,
    scope: ["concrete", "framing"],
    confidence: 0.9,
  }));

  mockMergeExtractionResults.mockImplementation((extractions: unknown[]) => ({
    documents: extractions.length,
    merged: true,
    rooms: [{ name: "test", area_sf: 100 }],
  }));

  mockGenerateEstimate.mockReturnValue(buildEstimate());
  mockPersistEstimate.mockResolvedValue(true);
  mockLogUploadEvent.mockResolvedValue(undefined);

  mockIsR2Configured.mockReturnValue(true);
  mockGetR2ObjectBuffer.mockResolvedValue({
    bytes: Buffer.from("%PDF-1.4 mock"),
    sizeBytes: 112 * 1024 * 1024,
    contentType: "application/pdf",
  });
});

afterAll(() => {
  mkdirSync(REPORT_DIR, { recursive: true });

  const totals = {
    total: caseRecords.length,
    passed: caseRecords.filter((c) => c.status === "pass").length,
    failed: caseRecords.filter((c) => c.status === "fail").length,
  };

  const report = {
    suite: "upload-reliability-gauntlet",
    generatedAt: FIXED_NOW,
    deterministic: true,
    ciFriendly: true,
    totals,
    cases: caseRecords,
  };

  writeFileSync(REPORT_JSON, `${JSON.stringify(report, null, 2)}\n`, "utf8");

  const md = [
    "# Upload Reliability Gauntlet",
    "",
    `- Generated: ${FIXED_NOW}`,
    `- Total cases: ${totals.total}`,
    `- Passed: ${totals.passed}`,
    `- Failed: ${totals.failed}`,
    "",
    "## Case Results",
    "",
    "| Case | Category | Status | Notes |",
    "|---|---|---|---|",
    ...caseRecords.map((c) => `| ${c.id} | ${c.category} | ${c.status.toUpperCase()} | ${c.notes} |`),
    "",
    "## Coverage",
    "",
    "- tiny/small upload path via server multipart",
    "- medium file upload (20MB) server path",
    "- large direct-upload path (112MB) via directUploads metadata + R2 fetch",
    "- estimate generation verification (generateEstimate + persistEstimate)",
    "- mobile-web-like constraints simulated (timeout/failure handling and partial success)",
  ].join("\n");

  writeFileSync(REPORT_MD, `${md}\n`, "utf8");
});

describe("upload reliability gauntlet", () => {
  it("tiny/small/medium matrix reaches estimate generation path", async () => {
    const { POST } = await import("@/app/api/upload/route");

    const form = new FormData();
    form.append("files", fileOfSize("tiny-plan.pdf", 24 * 1024)); // 24KB
    form.append("files", fileOfSize("small-plan.pdf", 1 * 1024 * 1024)); // 1MB
    form.append("files", fileOfSize("medium-plan.pdf", 20 * 1024 * 1024)); // 20MB

    const req = new NextRequest("http://localhost:3000/api/upload", {
      method: "POST",
      body: form,
    });

    const res = await POST(req);
    const body = await res.json();

    try {
      expect(res.status).toBe(200);
      expect(body.status).toBe("complete");
      expect(body.documentsProcessed).toBe(3);
      expect(mockGenerateEstimate).toHaveBeenCalledTimes(1);
      expect(mockPersistEstimate).toHaveBeenCalledTimes(1);
      markCase({ id: "matrix-server-3", category: "medium", status: "pass", notes: "24KB + 1MB + 20MB processed; estimate persisted." });
      markCase({ id: "tiny-24kb", category: "tiny", status: "pass", notes: "Tiny file accepted in multipart path." });
      markCase({ id: "small-1mb", category: "small", status: "pass", notes: "Small file accepted in multipart path." });
    } catch (error) {
      markCase({ id: "matrix-server-3", category: "medium", status: "fail", notes: String(error) });
      throw error;
    }
  });

  it("large file direct-upload path (112MB) is processed and reaches estimate path", async () => {
    const { POST } = await import("@/app/api/upload/route");

    const form = new FormData();
    form.append("directUploads", JSON.stringify([
      {
        key: "user-1/up-112-large-blueprint.pdf",
        uploadId: "up-112",
        fileName: "large-blueprint.pdf",
      },
    ]));

    const req = new NextRequest("http://localhost:3000/api/upload", {
      method: "POST",
      body: form,
    });

    const res = await POST(req);
    const body = await res.json();

    try {
      expect(res.status).toBe(200);
      expect(body.documentsProcessed).toBe(1);
      expect(body.uploads?.[0]?.fileSize).toBe(112 * 1024 * 1024);
      expect(mockGetR2ObjectBuffer).toHaveBeenCalledTimes(1);
      expect(mockGenerateEstimate).toHaveBeenCalledTimes(1);
      markCase({ id: "large-direct-112mb", category: "large-direct", status: "pass", notes: "Direct upload metadata resolved from R2 and estimate generated." });
    } catch (error) {
      markCase({ id: "large-direct-112mb", category: "large-direct", status: "fail", notes: String(error) });
      throw error;
    }
  });

  it("mobile-web-like timeout/failure scenario keeps partial success deterministic", async () => {
    const { POST } = await import("@/app/api/upload/route");

    mockExtractFromDocument
      .mockRejectedValueOnce(new Error("TimeoutError: mobile uplink dropped"))
      .mockResolvedValueOnce({ source: "small-fallback.pdf", scope: ["electrical"], confidence: 0.88 });

    const form = new FormData();
    form.append("files", fileOfSize("medium-first.pdf", 20 * 1024 * 1024));
    form.append("files", fileOfSize("small-fallback.pdf", 512 * 1024));

    const req = new NextRequest("http://localhost:3000/api/upload", {
      method: "POST",
      body: form,
    });

    const res = await POST(req);
    const body = await res.json();

    try {
      expect(res.status).toBe(200);
      expect(body.documentsProcessed).toBe(1);
      expect(body.failedDocuments).toBe(1);
      expect(body.failedFiles?.[0]?.reason).toContain("TimeoutError");
      expect(mockGenerateEstimate).toHaveBeenCalledTimes(1);
      markCase({ id: "mobile-timeout-partial", category: "mobile-constraints", status: "pass", notes: "Simulated timeout on first file; fallback file still drove estimate generation." });
    } catch (error) {
      markCase({ id: "mobile-timeout-partial", category: "mobile-constraints", status: "fail", notes: String(error) });
      throw error;
    }
  });

  it("fails deterministically when all direct uploads fail ownership/lookup", async () => {
    const { POST } = await import("@/app/api/upload/route");

    const form = new FormData();
    form.append("directUploads", JSON.stringify([
      { key: "other-user/up-1-file.pdf", uploadId: "up-1", fileName: "wrong-owner.pdf" },
    ]));

    const req = new NextRequest("http://localhost:3000/api/upload", {
      method: "POST",
      body: form,
    });

    const res = await POST(req);
    const body = await res.json();

    try {
      expect(res.status).toBe(400);
      expect(body.error).toContain("Document analysis failed");
      expect(mockGenerateEstimate).not.toHaveBeenCalled();
      markCase({ id: "direct-ownership-guard", category: "mobile-constraints", status: "pass", notes: "Invalid ownership rejected before estimate generation." });
    } catch (error) {
      markCase({ id: "direct-ownership-guard", category: "mobile-constraints", status: "fail", notes: String(error) });
      throw error;
    }
  });
});
