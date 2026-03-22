/**
 * Batch Upload API — POST /api/upload/batch
 *
 * Accepts multiple files (up to 10, 50MB each).
 * Processes them sequentially using the iterative refinement pipeline.
 * Streams progress via Server-Sent Events (SSE).
 *
 * Credits: 1 credit per document (deducted upfront).
 * If a document fails extraction, credit is NOT refunded (system still processed it).
 *
 * SSE Event stream format:
 *   data: {"type":"classify","file":"plan.pdf","docType":"floor_plan","index":1,"total":3}
 *   data: {"type":"extracting","file":"plan.pdf","index":1,"total":3}
 *   data: {"type":"merging","file":"plan.pdf","index":1,"total":3}
 *   data: {"type":"conflict","conflict":{...}}
 *   data: {"type":"synthesizing"}
 *   data: {"type":"complete","estimateId":"uuid","conflicts":2}
 *   data: {"type":"error","file":"bad.pdf","message":"..."}
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@supabase/supabase-js";
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { writeFile, unlink } from "fs/promises";
import { join } from "path";
import { exec } from "child_process";
import { promisify } from "util";
import { v4 as uuidv4 } from "uuid";
import os from "os";

import {
  processDocuments,
  type ProcessingFile,
  type ProgressEvent,
} from "@/lib/multi-doc-processor";
import { generateEstimate } from "@/lib/estimate-engine";
import { scanForNIC, applyNICExclusionsToLineItems } from "@/lib/nic-scanner";
import { upsertProfile, deductCredits, saveEstimate, adminDb } from "@/lib/db";

const execAsync = promisify(exec);

const MAX_FILES = 50;
const MAX_FILE_SIZE = 500 * 1024 * 1024; // 500MB (higher requires Presigned URLs)
const ALLOWED_EXTENSIONS = ["jpg", "jpeg", "png", "gif", "webp", "pdf", "dwg", "dxf"];

type FormFileLike = Blob & { name: string; type: string; size: number; arrayBuffer(): Promise<ArrayBuffer> };

function isFormFile(value: unknown): value is FormFileLike {
  if (!value || typeof value !== "object") return false;

  const candidate = value as Partial<FormFileLike>;
  return (
    typeof candidate.name === "string" &&
    typeof candidate.type === "string" &&
    typeof candidate.size === "number" &&
    typeof candidate.arrayBuffer === "function"
  );
}

// ─── Auth helper ──────────────────────────────────────────────────────────────

async function getUser(request: NextRequest) {
  const authHeader = request.headers.get("Authorization");
  const bearerToken = authHeader?.startsWith("Bearer ") ? authHeader.slice(7) : null;

  if (bearerToken) {
    const supabase = createClient(
      process.env.NEXT_PUBLIC_SUPABASE_URL!,
      process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
    );
    const { data, error } = await supabase.auth.getUser(bearerToken);
    if (error || !data.user) return null;
    return data.user;
  }

  const cookieStore = await cookies();
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll: () => cookieStore.getAll(),
        setAll: (toSet) => toSet.forEach(({ name, value, options }) => cookieStore.set(name, value, options)),
      },
    }
  );
  const { data, error } = await supabase.auth.getUser();
  if (error || !data.user) return null;
  return data.user;
}

// ─── DWG/DXF Parser helper ───────────────────────────────────────────────────

async function parseCadFile(buffer: Buffer, filename: string): Promise<string> {
  const tempDir = os.tmpdir();
  const tempPath = join(tempDir, `${uuidv4()}_${filename}`);
  try {
    await writeFile(tempPath, buffer);

    // Try ezdxf Python parser (handles DXF natively; DWG via ezdxf recover mode)
    const parserScript = join(process.cwd(), "src/lib/dwg_parser.py");
    const { stdout, stderr } = await execAsync(`python3 "${parserScript}" "${tempPath}"`);

    if (stdout && stdout.trim().startsWith("{")) {
      return stdout.trim(); // JSON summary from Python parser
    }
    console.warn("[CAD] Parser stderr:", stderr);
    return JSON.stringify({ error: "parser_failed", filename });
  } catch (err) {
    console.error("[CAD] Parse error:", err);
    return JSON.stringify({ error: "parse_exception", filename });
  } finally {
    try { await unlink(tempPath); } catch {}
  }
}

// ─── POST handler ─────────────────────────────────────────────────────────────

export async function POST(request: NextRequest) {
  // 1. Auth
  const user = await getUser(request);
  if (!user) {
    return NextResponse.json({ error: "Unauthorized. Please sign in." }, { status: 401 });
  }

  // 2. Parse multipart form
  let formData: FormData;
  try {
    formData = await request.formData();
  } catch {
    return NextResponse.json({ error: "Invalid form data" }, { status: 400 });
  }

  const rawFiles = formData.getAll("files").filter(isFormFile) as FormFileLike[];
  const locationParam = (formData.get("location") as string) || "National Average";
  const markupParam = parseInt(formData.get("markup") as string || "25", 10);

  if (!rawFiles || rawFiles.length === 0) {
    return NextResponse.json({ error: "No files provided" }, { status: 400 });
  }

  if (rawFiles.length > MAX_FILES) {
    return NextResponse.json({ error: `Maximum ${MAX_FILES} files per batch` }, { status: 400 });
  }

  // 3. Validate files
  const validationErrors: string[] = [];
  for (const file of rawFiles) {
    const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      validationErrors.push(`${file.name}: unsupported type (${ext})`);
    }
    if (file.size > MAX_FILE_SIZE) {
      validationErrors.push(`${file.name}: exceeds 50MB limit`);
    }
  }
  if (validationErrors.length > 0) {
    return NextResponse.json({ error: "File validation failed", details: validationErrors }, { status: 400 });
  }

  // 4. Ensure profile + deduct credits (1 per file)
  await upsertProfile(user.id, user.email || '');
  const credited = await deductCredits(user.id, rawFiles.length);
  if (!credited) {
    return NextResponse.json(
      { error: `Insufficient credits. Need ${rawFiles.length} credits (1 per document). Purchase more at buildbid.app/billing` },
      { status: 402 }
    );
  }

  // 5. Prepare processing files
  const processingFiles: ProcessingFile[] = [];
  for (const file of rawFiles) {
    const buffer = Buffer.from(await file.arrayBuffer());
    const isCad = /\.(dwg|dxf)$/i.test(file.name);

    let base64: string;
    if (isCad) {
      // Parse CAD → JSON summary, encode as base64 for the processor
      const cadJson = await parseCadFile(buffer, file.name);
      base64 = Buffer.from(cadJson).toString("base64");
    } else {
      base64 = buffer.toString("base64");
    }

    processingFiles.push({
      filename: file.name,
      mimeType: file.type || "application/octet-stream",
      base64,
      buffer,
      isCad,
      size: file.size,
    });
  }

  // 6. Stream SSE response
  const encoder = new TextEncoder();

  const stream = new ReadableStream({
    async start(controller) {
      const send = (event: ProgressEvent | { type: string; [key: string]: unknown }) => {
        try {
          controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));
        } catch {
          // Client disconnected
        }
      };

      let finalModel = null;

      try {
        // Process documents iteratively
        for await (const event of processDocuments(processingFiles)) {
          send(event);

          if (event.type === "complete") {
            finalModel = event.model;
          }
        }

        if (!finalModel) {
          send({ type: "fatal", message: "Processing pipeline failed to complete" });
          controller.close();
          return;
        }

        // 7. Generate estimate from merged extraction
        const estimate = generateEstimate(finalModel.mergedExtraction, {
          markup: markupParam,
          location: locationParam,
        });

        // 7b. NIC Scanner — detect exclusionary language and zero out affected items
        const nicResult = await scanForNIC(finalModel.mergedExtraction);
        if (nicResult.exclusions.length > 0) {
          const { items: updatedItems, totalExcluded } = applyNICExclusionsToLineItems(
            estimate.lineItems,
            nicResult.exclusions
          );
          estimate.lineItems = updatedItems;
          (estimate as unknown as Record<string, unknown>).nicExclusions = nicResult.exclusions.map(e => ({
            ...e,
            costImpact: totalExcluded / nicResult.exclusions.length, // approximate per-item
          }));
          (estimate as unknown as Record<string, unknown>).conflictCount = finalModel.conflicts.filter(c => c.severity === "high").length;
          console.log(`[Batch] NIC scanner: ${nicResult.exclusions.length} exclusions, $${totalExcluded.toFixed(0)} zeroed out`);
        }

        // 8. Save blueprint files to Supabase Storage
        let primaryBlueprintUrl: string | null = null;
        for (const pf of processingFiles) {
          try {
            const storagePath = `${user.id}/${estimate.id}/${pf.filename}`;
            const { error: storageErr } = await adminDb.storage
              .from("blueprints")
              .upload(storagePath, pf.buffer!, {
                contentType: pf.mimeType,
                upsert: false,
              });

            if (!storageErr) {
              const { data: urlData } = adminDb.storage
                .from("blueprints")
                .getPublicUrl(storagePath);

              if (!primaryBlueprintUrl) primaryBlueprintUrl = urlData.publicUrl;
              console.log(`[Batch] Stored: ${storagePath}`);
            } else {
              console.warn(`[Batch] Storage error for ${pf.filename}:`, storageErr.message);
            }
          } catch (storageEx) {
            console.warn(`[Batch] Storage exception for ${pf.filename}:`, storageEx);
          }
        }

        // 9. Persist estimate with processing metadata
        const estimateWithMeta = {
          ...estimate,
          documentCount: processingFiles.length,
          documentContributions: finalModel.documentContributions,
          conflicts: finalModel.conflicts,
          processingLog: finalModel.processingLog,
        };

        const saved = await saveEstimate({
          id: estimate.id,
          userId: user.id,
          projectName: `Project (${processingFiles.length} document${processingFiles.length > 1 ? "s" : ""})`,
          data: estimateWithMeta,
          blueprintUrl: primaryBlueprintUrl ?? undefined,
        });

        if (saved) {
          console.log(`[Batch] Estimate ${estimate.id} persisted with ${processingFiles.length} docs`);
        } else {
          console.warn(`[Batch] Supabase save failed for ${estimate.id}`);
        }

        // 10. Send final success event
        send({
          type: "done",
          estimateId: estimate.id,
          total: estimate.total,
          rooms: estimate.rooms.length,
          lineItems: estimate.lineItems.length,
          confidence: estimate.confidence,
          conflicts: finalModel.conflicts.length,
          highSeverityConflicts: finalModel.conflicts.filter(c => c.severity === "high").length,
          documentCount: processingFiles.length,
          processingLog: finalModel.processingLog,
        });

      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        console.error("[Batch] Fatal error:", err);
        send({ type: "fatal", message });
      } finally {
        controller.close();
      }
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      "Connection": "keep-alive",
      "X-Accel-Buffering": "no",  // Disable nginx buffering (Railway)
    },
  });
}
