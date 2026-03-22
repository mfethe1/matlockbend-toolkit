import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { getR2PresignedUploadUrl, isR2Configured } from "@/lib/r2-storage";
import { v4 as uuidv4 } from "uuid";
import { MAX_DIRECT_UPLOAD_BYTES } from "@/lib/upload-policy";

export const dynamic = "force-dynamic";

function getCorrelationId(request: NextRequest): string {
  return request.headers.get("x-correlation-id") || crypto.randomUUID();
}

function jsonError(params: { status: number; code: string; message: string; correlationId: string }) {
  return NextResponse.json(
    {
      error: params.message,
      code: params.code,
      correlationId: params.correlationId,
    },
    { status: params.status },
  );
}

/**
 * POST /api/upload/presign — Get a presigned URL for direct client-to-R2 upload.
 *
 * This allows the browser to upload files directly to Cloudflare R2,
 * completely bypassing our server's memory/timeout limits.
 * Supports files up to 500MB for reliable extraction flow.
 *
 * Request body: { fileName: string, mimeType: string, fileSize: number }
 * Response: { uploadUrl: string, key: string, uploadId: string }
 */
export async function POST(request: NextRequest) {
  const correlationId = getCorrelationId(request);

  try {
    // Auth check
    const supabase = await createClient();
    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser();

    if (authError || !user) {
      return jsonError({
        status: 401,
        code: "UPLOAD_UNAUTHORIZED",
        message: "Unauthorized",
        correlationId,
      });
    }

    if (!isR2Configured()) {
      return jsonError({
        status: 503,
        code: "UPLOAD_R2_NOT_CONFIGURED",
        message: "Cloud storage not configured. Files up to 500MB are handled via standard upload.",
        correlationId,
      });
    }

    const body = await request.json();
    const { fileName, mimeType, fileSize } = body as {
      fileName: string;
      mimeType: string;
      fileSize: number;
    };

    if (!fileName || !fileSize) {
      return jsonError({
        status: 400,
        code: "UPLOAD_PRESIGN_BAD_REQUEST",
        message: "fileName and fileSize required",
        correlationId,
      });
    }

    // 500MB hard limit for current analysis pipeline reliability
    const MAX_SIZE = MAX_DIRECT_UPLOAD_BYTES;
    if (fileSize > MAX_SIZE) {
      return jsonError({
        status: 413,
        code: "UPLOAD_FILE_TOO_LARGE",
        message: `File too large. Maximum: 500MB. Your file: ${(fileSize / 1024 / 1024).toFixed(1)}MB`,
        correlationId,
      });
    }

    const uploadId = uuidv4();
    const safeName = fileName.replace(/[^a-zA-Z0-9._-]/g, "_");
    const key = `${user.id}/${uploadId}-${safeName}`;

    const uploadUrl = await getR2PresignedUploadUrl(
      key,
      mimeType || "application/octet-stream",
      3600, // 1 hour to complete upload
    );

    if (!uploadUrl) {
      return jsonError({
        status: 500,
        code: "UPLOAD_PRESIGN_GENERATION_FAILED",
        message: "Failed to generate upload URL",
        correlationId,
      });
    }

    return NextResponse.json({
      uploadUrl,
      key,
      uploadId,
      maxSize: MAX_SIZE,
      expiresIn: 3600,
    });
  } catch (err) {
    console.error(`[Presign:${correlationId}] Error:`, err);
    return jsonError({
      status: 500,
      code: "UPLOAD_PRESIGN_INTERNAL_ERROR",
      message: "Failed to generate presigned URL",
      correlationId,
    });
  }
}
