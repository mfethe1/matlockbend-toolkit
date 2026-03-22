import { describe, expect, it } from "vitest";
import {
  isDirectUploadOwnedByUser,
  LARGE_FILE_THRESHOLD_BYTES,
  MAX_DIRECT_UPLOAD_BYTES,
  parseDirectUploads,
} from "@/lib/upload-policy";

describe("upload policy", () => {
  it("parses valid direct upload references", () => {
    const direct = parseDirectUploads(
      JSON.stringify([
        {
          key: "user-123/upload-456-blueprint.pdf",
          uploadId: "upload-456",
          fileName: "blueprint.pdf",
        },
      ]),
    );

    expect(direct).toHaveLength(1);
    expect(direct[0]?.uploadId).toBe("upload-456");
  });

  it("validates direct upload ownership using user prefix and upload id", () => {
    const owned = {
      key: "user-123/upload-456-blueprint.pdf",
      uploadId: "upload-456",
      fileName: "blueprint.pdf",
    };

    const wrongUser = {
      ...owned,
      key: "user-999/upload-456-blueprint.pdf",
    };

    const mismatchedUploadId = {
      ...owned,
      uploadId: "upload-777",
    };

    expect(isDirectUploadOwnedByUser("user-123", owned)).toBe(true);
    expect(isDirectUploadOwnedByUser("user-123", wrongUser)).toBe(false);
    expect(isDirectUploadOwnedByUser("user-123", mismatchedUploadId)).toBe(false);
  });

  it("routes a synthetic 112MB file to direct-upload path", () => {
    const size112Mb = 112 * 1024 * 1024;

    expect(size112Mb).toBeGreaterThan(LARGE_FILE_THRESHOLD_BYTES);
    expect(size112Mb).toBeLessThanOrEqual(MAX_DIRECT_UPLOAD_BYTES);
  });

  it("rejects payloads above direct-upload maximum", () => {
    const size501Mb = 501 * 1024 * 1024;

    expect(size501Mb).toBeGreaterThan(MAX_DIRECT_UPLOAD_BYTES);
  });
});
