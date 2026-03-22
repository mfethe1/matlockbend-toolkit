import { createClient } from "@supabase/supabase-js";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { uploadToR2, isR2Configured } from "./r2-storage";

export type UploadStorageResult = {
  provider: "r2" | "supabase" | "local";
  path: string;
  sizeBytes: number;
};

/** Supabase default limit increased for large blueprint support */
const SUPABASE_MAX_FILE_SIZE = 500 * 1024 * 1024;

function safeFileName(name: string): string {
  return name.replace(/[^a-zA-Z0-9._-]/g, "_");
}

/**
 * Persist an uploaded file with tiered storage:
 *   1. R2 (preferred for all sizes, especially >50MB — up to 5GB)
 *   2. Supabase Storage (files ≤50MB, free tier)
 *   3. Local filesystem (fallback)
 */
export async function persistUpload(params: {
  bytes: Buffer;
  fileName: string;
  mimeType: string;
  uploadId: string;
  userId?: string | null;
}): Promise<UploadStorageResult> {
  const { bytes, fileName, mimeType, uploadId, userId } = params;
  const safeName = safeFileName(fileName);
  const objectPath = `${userId ?? "anon"}/${uploadId}-${safeName}`;
  const sizeMB = (bytes.length / 1024 / 1024).toFixed(1);

  // ─── Tier 1: Cloudflare R2 (up to 5GB, multipart for >100MB) ──────
  if (isR2Configured()) {
    try {
      const result = await uploadToR2({
        bytes,
        key: objectPath,
        contentType: mimeType || "application/octet-stream",
      });
      if (result) {
        console.log(`[UploadStorage] R2 ✅ ${sizeMB}MB → ${objectPath}`);
        return { provider: "r2", path: result.key, sizeBytes: result.sizeBytes };
      }
    } catch (err) {
      console.error(`[UploadStorage] R2 failed for ${fileName}, falling back:`, err);
    }
  }

  // ─── Tier 2: Supabase Storage (≤50MB) ─────────────────────────────
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const serviceRoleKey = process.env.SUPABASE_SERVICE_ROLE_KEY;

  if (
    supabaseUrl &&
    serviceRoleKey &&
    /^https?:\/\//.test(supabaseUrl) &&
    bytes.length <= SUPABASE_MAX_FILE_SIZE
  ) {
    const supabase = createClient(supabaseUrl, serviceRoleKey);
    const { error } = await supabase.storage.from("blueprints").upload(objectPath, bytes, {
      contentType: mimeType || "application/octet-stream",
      upsert: false,
    });

    if (!error) {
      console.log(`[UploadStorage] Supabase ✅ ${sizeMB}MB → ${objectPath}`);
      return { provider: "supabase", path: objectPath, sizeBytes: bytes.length };
    }

    console.error("[UploadStorage] Supabase upload failed, falling back to local:", error.message);
  } else if (bytes.length > SUPABASE_MAX_FILE_SIZE && !isR2Configured()) {
    console.log(
      `[UploadStorage] File ${fileName} is ${sizeMB}MB — exceeds Supabase 50MB limit, R2 not configured, using local`,
    );
  }

  // ─── Tier 3: Local filesystem (last resort) ───────────────────────
  const uploadsDir = path.join(process.cwd(), "uploads");
  await mkdir(uploadsDir, { recursive: true });
  const localPath = path.join(uploadsDir, `${uploadId}-${safeName}`);
  await writeFile(localPath, bytes);
  console.log(`[UploadStorage] Local ✅ ${sizeMB}MB → ${localPath}`);
  return { provider: "local", path: localPath, sizeBytes: bytes.length };
}
