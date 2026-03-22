import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { extractFromDocument, mergeExtractionResults } from "@/lib/extraction";
import { generateEstimate } from "@/lib/estimate-engine";
import { v4 as uuidv4 } from "uuid";
import { persistUpload } from "@/lib/upload-storage";
import { logUploadEvent, redactEmail, redactFileName } from "@/lib/upload-audit";
import { persistEstimate } from "@/lib/estimate-storage";
import { getR2ObjectBuffer, isR2Configured } from "@/lib/r2-storage";
import { MAX_SERVER_FILE_BYTES, MAX_SERVER_UPLOAD_BYTES, parseDirectUploads, isDirectUploadOwnedByUser } from "@/lib/upload-policy";
import { deductCredits } from "@/lib/db";
import { getUsageActorSnapshot, logUsageEvent, type UsageActorSnapshot } from "@/lib/usage-audit";

export const dynamic = "force-dynamic";

// Keep route maxDuration and internal timeout aligned so we return JSON
// before the platform edge/runtime can terminate the request.
export const maxDuration = 300; // 5 minutes hard cap
const UPLOAD_PROCESSING_TIMEOUT_MS = 270_000; // 4.5 minutes

class UploadRouteError extends Error {
  code: string;
  status: number;
  safeMessage: string;

  constructor(params: { code: string; status: number; safeMessage: string; message?: string }) {
    super(params.message ?? params.safeMessage);
    this.name = "UploadRouteError";
    this.code = params.code;
    this.status = params.status;
    this.safeMessage = params.safeMessage;
  }
}

function jsonError(params: {
  status: number;
  code: string;
  message: string;
  correlationId: string;
  failedFiles?: Array<{ fileName: string; reason: string }>;
}) {
  return NextResponse.json(
    {
      error: params.message,
      code: params.code,
      correlationId: params.correlationId,
      failedFiles: params.failedFiles,
    },
    { status: params.status },
  );
}

function getCorrelationId(request: NextRequest): string {
  return request.headers.get("x-correlation-id") || crypto.randomUUID();
}

function collectUploadedFiles(formData: FormData): File[] {
  const explicit = [
    ...formData.getAll("files"),
    ...formData.getAll("file"),
    ...formData.getAll("files[]"),
    ...formData.getAll("file[]"),
  ];

  // Mobile/web form builders sometimes send indexed keys: files[0], files[1], file[0], ...
  for (const [key, value] of formData.entries()) {
    if (!/^files?\[\d+\]$/i.test(key)) continue;
    explicit.push(value);
  }

  return explicit.filter((f): f is File => f instanceof File);
}

async function withRouteTimeout<T>(work: Promise<T>): Promise<T> {
  let timeoutHandle: ReturnType<typeof setTimeout> | undefined;

  const timeoutPromise = new Promise<never>((_, reject) => {
    timeoutHandle = setTimeout(() => {
      reject(new UploadRouteError({
        code: "UPLOAD_TIMEOUT",
        status: 524,
        safeMessage: "Upload timed out. Try a smaller file or check your connection.",
      }));
    }, UPLOAD_PROCESSING_TIMEOUT_MS);
  });

  try {
    return await Promise.race([work, timeoutPromise]);
  } finally {
    if (timeoutHandle) {
      clearTimeout(timeoutHandle);
    }
  }
}

export async function POST(request: NextRequest) {
  const correlationId = getCorrelationId(request);
  let usageActor: UsageActorSnapshot | null = null;

  try {
    return await withRouteTimeout((async () => {
      let userId: string | null = null;
      let userEmail: string | null = null;

    // ─── Authentication ──────────────────────────────────────────────────
    const supabase = await createClient();
    const { data: { user }, error: authError } = await supabase.auth.getUser();

    if (authError || !user) {
      console.warn(`[Upload:${correlationId}] Unauthorized attempt:`, authError?.message);
      await logUsageEvent({
        route: "/api/upload",
        eventName: "upload_blocked_unauthenticated",
        statusCode: 401,
        success: false,
        blocked: true,
        generatedOutput: {
          code: "UPLOAD_UNAUTHORIZED",
          message: "Unauthorized — please sign in.",
        },
        metadata: { correlationId },
      });
      return jsonError({
        status: 401,
        code: "UPLOAD_UNAUTHORIZED",
        message: "Unauthorized — please sign in.",
        correlationId,
      });
    }

    userId = user.id;
    userEmail = user.email ?? null;
    usageActor = await getUsageActorSnapshot(user.id, user.email ?? null);

    // ─── Credit Check ───────────────────────────────────────────────────
    // Deduct 1 credit per upload. Users start with 10 free credits.
    const hasCredits = await deductCredits(user.id, 1, "estimate_upload");
    if (!hasCredits) {
      console.warn(`[Upload:${correlationId}] User ${userId} has insufficient credits`);
      await logUsageEvent({
        route: "/api/upload",
        eventName: "upload_blocked_insufficient_credits",
        statusCode: 402,
        success: false,
        blocked: true,
        actor: usageActor,
        generatedOutput: {
          code: "INSUFFICIENT_CREDITS",
          message: "You've used all your estimation credits. Purchase more at buildbid.app/billing to continue generating estimates.",
        },
        metadata: { correlationId },
      });
      return jsonError({
        status: 402,
        code: "INSUFFICIENT_CREDITS",
        message: "You've used all your estimation credits. Purchase more at buildbid.app/billing to continue generating estimates.",
        correlationId,
      });
    }

    // ─── File Processing ────────────────────────────────────────────────
    let formData: FormData;
    try {
      const contentLength = parseInt(request.headers.get("content-length") || "0", 10);
      if (contentLength > MAX_SERVER_UPLOAD_BYTES) {
        return jsonError({
          status: 413,
          code: "UPLOAD_PAYLOAD_TOO_LARGE",
          message: `Upload payload too large (${(contentLength / 1024 / 1024).toFixed(0)}MB). Maximum direct server payload: 500MB.`,
          correlationId,
        });
      }

      formData = await request.formData();
    } catch (formError) {
      const msg = formError instanceof Error ? formError.message : "Unknown parse error";
      console.error(`[Upload:${correlationId}] FormData parse error:`, msg);
      return jsonError({
        status: 400,
        code: "UPLOAD_FORMDATA_PARSE_FAILED",
        message: "Upload request could not be read. This can happen on unstable mobile connections. Please retry.",
        correlationId,
      });
    }

    const files = collectUploadedFiles(formData);
    const directUploads = parseDirectUploads(formData.get("directUploads"));
    const userProjectName = (formData.get("projectName") as string)?.trim() || null;
    const rawPrompt = (formData.get("prompt") as string)?.trim() || null;

    const requestedInput = {
      projectName: userProjectName,
      serverFileCount: files.length,
      directUploadCount: directUploads.length,
      requestedFiles: files.map((file) => ({
        fileName: file.name,
        mimeType: file.type || "application/octet-stream",
        fileSize: file.size,
      })),
      directUploads: directUploads.map((upload) => ({
        uploadId: upload.uploadId,
        key: upload.key,
        fileName: upload.fileName,
      })),
    };

    if (files.length === 0 && directUploads.length === 0) {
      return jsonError({
        status: 400,
        code: "UPLOAD_NO_FILES",
        message: "No files provided.",
        correlationId,
      });
    }

    const oversized = files.filter(f => f.size > MAX_SERVER_FILE_BYTES);
    if (oversized.length > 0) {
      return jsonError({
        status: 413,
        code: "UPLOAD_FILE_TOO_LARGE",
        message: `${oversized.length} file(s) exceed ${Math.round(MAX_SERVER_FILE_BYTES / 1024 / 1024)}MB server limit: ${oversized.map(f => f.name).join(", ")}. Use cloud direct upload for larger files.`,
        correlationId,
      });
    }

    console.log(`[Upload:${correlationId}] User ${userId} (${redactEmail(userEmail)}) uploading ${files.length} server file(s), ${directUploads.length} direct file(s)...`);

    const extractions = [];
    const uploadsMeta: Array<{
      uploadId: string;
      fileName: string;
      mimeType: string;
      fileSize: number;
      storageProvider: "r2" | "supabase" | "local";
      storagePath: string;
    }> = [];
    const failedFiles: Array<{ fileName: string; reason: string }> = [];

    for (const file of files) {
      const bytes = await file.arrayBuffer();
      const buffer = Buffer.from(bytes);
      const mimeType = file.type || "application/octet-stream";
      const fileSizeMB = file.size / 1024 / 1024;

      console.log(`[Upload:${correlationId}] Processing server upload ${redactFileName(file.name)} (${fileSizeMB.toFixed(1)}MB, ${mimeType})`);

      try {
        const uploadId = uuidv4();

        const storage = await persistUpload({
          bytes: buffer,
          fileName: file.name,
          mimeType,
          uploadId,
          userId,
        });

        const base64 = buffer.toString("base64");
        const extraction = await extractFromDocument(base64, mimeType, file.name);
        extractions.push(extraction);

        uploadsMeta.push({
          uploadId,
          fileName: file.name,
          mimeType,
          fileSize: file.size,
          storageProvider: storage.provider,
          storagePath: storage.path,
        });
      } catch (fileError) {
        console.error(`[Upload:${correlationId}] Error processing ${redactFileName(file.name)}:`, fileError);
        failedFiles.push({
          fileName: file.name,
          reason: fileError instanceof Error ? `${fileError.message} | ${fileError.stack?.split("\n").slice(0, 3).join(" | ")}` : "AI analysis failed",
        });
      }
    }

    for (const direct of directUploads) {
      try {
        if (!isDirectUploadOwnedByUser(userId, direct)) {
          failedFiles.push({
            fileName: direct.fileName,
            reason: "Direct upload ownership validation failed.",
          });
          continue;
        }

        if (!isR2Configured()) {
          failedFiles.push({
            fileName: direct.fileName,
            reason: "Cloud storage not configured on server.",
          });
          continue;
        }

        const head = await getR2ObjectBuffer(direct.key);
        if (!head) {
          failedFiles.push({
            fileName: direct.fileName,
            reason: "Cloud upload was not found. Please re-upload.",
          });
          continue;
        }

        const mimeType = head.contentType || "application/octet-stream";
        const fileSize = head.sizeBytes;
        const fileSizeMB = fileSize / 1024 / 1024;

        console.log(`[Upload:${correlationId}] Processing direct upload ${redactFileName(direct.fileName)} (${fileSizeMB.toFixed(1)}MB, ${mimeType})`);

        const base64 = head.bytes.toString("base64");
        const extraction = await extractFromDocument(base64, mimeType, direct.fileName);
        extractions.push(extraction);

        uploadsMeta.push({
          uploadId: direct.uploadId,
          fileName: direct.fileName,
          mimeType,
          fileSize,
          storageProvider: "r2",
          storagePath: direct.key,
        });
      } catch (directErr) {
        console.error(`[Upload:${correlationId}] Error processing direct upload ${redactFileName(direct.fileName)}:`, directErr);
        failedFiles.push({
          fileName: direct.fileName,
          reason: directErr instanceof Error ? directErr.message : "AI analysis failed",
        });
      }
    }

    if (extractions.length === 0) {
      return jsonError({
        status: 400,
        code: "UPLOAD_ANALYSIS_EMPTY",
        message: "Document analysis failed. We couldn't reliably extract data from any provided documents.",
        correlationId,
        failedFiles,
      });
    }

    const mergedExtraction = mergeExtractionResults(extractions);

    // Guard: if extraction succeeded but produced nothing useful, surface a clear error
    const hasContent =
      (mergedExtraction.rooms?.length ?? 0) > 0 ||
      (mergedExtraction.line_items?.length ?? 0) > 0 ||
      (mergedExtraction.lots?.length ?? 0) > 0;

    if (!hasContent) {
      console.warn(`[Upload:${correlationId}] Extraction returned no usable content for`, uploadsMeta.map(u => u.fileName).join(", "));
      return jsonError({
        status: 400,
        code: "UPLOAD_ANALYSIS_EMPTY",
        message: "We couldn't extract construction data from this document. For best results, upload a PDF blueprint, floor plan, or site plan. Financial spreadsheets and text documents are not supported.",
        correlationId,
        failedFiles,
      });
    }

    const estimate = generateEstimate(mergedExtraction, {
      markup: 20,
      location: "National Average",
    });

    // User-provided project name takes priority over AI-detected name
    const finalProjectName = userProjectName || estimate.projectName;

    await persistEstimate(estimate, userId, {
      projectName: finalProjectName,
      rawPrompt: rawPrompt,
    });

    for (const upload of uploadsMeta) {
      await logUploadEvent({
        ...upload,
        estimateId: estimate.id,
        userId,
        userEmail,
      }).catch(err => console.warn(`[Upload:${correlationId}] Audit log skipped:`, err.message));
    }

    await logUsageEvent({
      route: "/api/upload",
      eventName: "estimate_generated_from_upload",
      statusCode: 200,
      success: true,
      blocked: false,
      estimateId: estimate.id,
      actor: usageActor,
      rawInput: requestedInput,
      uploadRefs: uploadsMeta.map((upload) => ({
        uploadId: upload.uploadId,
        fileName: upload.fileName,
        mimeType: upload.mimeType,
        fileSize: upload.fileSize,
        storageProvider: upload.storageProvider,
        storagePath: upload.storagePath,
      })),
      generatedOutput: {
        estimateId: estimate.id,
        documentsProcessed: extractions.length,
        failedDocuments: failedFiles.length,
        projectName: finalProjectName,
        lineItemCount: estimate.lineItems?.length ?? 0,
        total: estimate.total ?? null,
      },
      metadata: { correlationId },
    });

      return NextResponse.json({
        estimateId: estimate.id,
        status: "complete",
        documentsProcessed: extractions.length,
        failedDocuments: failedFiles.length,
        uploads: uploadsMeta,
        failedFiles,
        correlationId,
      });
    })());
  } catch (error) {
    const routeError = error instanceof UploadRouteError
      ? error
      : new UploadRouteError({
          code: "UPLOAD_INTERNAL_ERROR",
          status: 500,
          safeMessage: "Upload failed due to a temporary server error. Please retry.",
          message: error instanceof Error ? error.message : "Unknown upload failure",
        });

    console.error(`[Upload:${correlationId}] ${routeError.code}:`, routeError.message);
    await logUsageEvent({
      route: "/api/upload",
      eventName: "upload_failed",
      statusCode: routeError.status,
      success: false,
      blocked: routeError.status === 401 || routeError.status === 402,
      actor: usageActor,
      generatedOutput: {
        code: routeError.code,
        message: routeError.safeMessage,
      },
      metadata: { correlationId },
    });
    return NextResponse.json(
      {
        error: routeError.safeMessage,
        code: routeError.code,
        correlationId,
        // Temporary debug info — remove after fixing upload pipeline
        _debug: routeError.message,
        _stack: error instanceof Error ? error.stack?.split("\n").slice(0, 5).join(" | ") : undefined,
      },
      { status: routeError.status },
    );
  }
}
