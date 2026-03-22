/**
 * Cloudflare R2 storage client for large file uploads (up to 5GB per file).
 * Uses S3-compatible API with multipart upload for files >100MB.
 *
 * Required env vars:
 *   R2_ACCOUNT_ID        — Cloudflare account ID
 *   R2_ACCESS_KEY_ID     — R2 API token access key
 *   R2_SECRET_ACCESS_KEY — R2 API token secret key
 *   R2_BUCKET_NAME       — defaults to "buildbid-uploads"
 */

import {
  S3Client,
  PutObjectCommand,
  CreateMultipartUploadCommand,
  UploadPartCommand,
  CompleteMultipartUploadCommand,
  AbortMultipartUploadCommand,
  GetObjectCommand,
  HeadObjectCommand,
  DeleteObjectCommand,
} from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

// ─── Config ──────────────────────────────────────────────────────────────────

const ACCOUNT_ID = process.env.R2_ACCOUNT_ID ?? "";
const BUCKET = process.env.R2_BUCKET_NAME ?? "buildbid-app";

/** 100MB threshold — above this, use multipart */
const MULTIPART_THRESHOLD = 100 * 1024 * 1024;
/** 50MB chunk size for multipart (R2 minimum is 5MB) */
const CHUNK_SIZE = 50 * 1024 * 1024;

function getR2Client(): S3Client | null {
  if (!ACCOUNT_ID || !process.env.R2_ACCESS_KEY_ID || !process.env.R2_SECRET_ACCESS_KEY) {
    return null;
  }
  return new S3Client({
    region: "auto",
    endpoint: `https://${ACCOUNT_ID}.r2.cloudflarestorage.com`,
    credentials: {
      accessKeyId: process.env.R2_ACCESS_KEY_ID,
      secretAccessKey: process.env.R2_SECRET_ACCESS_KEY,
    },
  });
}

// ─── Simple Upload (≤100MB) ─────────────────────────────────────────────────

async function putObject(
  client: S3Client,
  key: string,
  body: Buffer,
  contentType: string,
): Promise<void> {
  await client.send(
    new PutObjectCommand({
      Bucket: BUCKET,
      Key: key,
      Body: body,
      ContentType: contentType,
    }),
  );
}

// ─── Multipart Upload (>100MB, up to 5GB) ───────────────────────────────────

async function multipartUpload(
  client: S3Client,
  key: string,
  body: Buffer,
  contentType: string,
  onProgress?: (uploaded: number, total: number) => void,
): Promise<void> {
  const { UploadId } = await client.send(
    new CreateMultipartUploadCommand({
      Bucket: BUCKET,
      Key: key,
      ContentType: contentType,
    }),
  );

  if (!UploadId) throw new Error("Failed to initiate multipart upload");

  const parts: { ETag: string; PartNumber: number }[] = [];
  const totalParts = Math.ceil(body.length / CHUNK_SIZE);

  try {
    for (let i = 0; i < totalParts; i++) {
      const start = i * CHUNK_SIZE;
      const end = Math.min(start + CHUNK_SIZE, body.length);
      const chunk = body.subarray(start, end);

      const { ETag } = await client.send(
        new UploadPartCommand({
          Bucket: BUCKET,
          Key: key,
          UploadId,
          PartNumber: i + 1,
          Body: chunk,
        }),
      );

      parts.push({ ETag: ETag!, PartNumber: i + 1 });
      onProgress?.(end, body.length);
    }

    await client.send(
      new CompleteMultipartUploadCommand({
        Bucket: BUCKET,
        Key: key,
        UploadId,
        MultipartUpload: { Parts: parts },
      }),
    );
  } catch (err) {
    // Abort on failure to clean up partial uploads
    await client.send(
      new AbortMultipartUploadCommand({ Bucket: BUCKET, Key: key, UploadId }),
    ).catch(() => {});
    throw err;
  }
}

// ─── Public API ─────────────────────────────────────────────────────────────

export type R2UploadResult = {
  provider: "r2";
  key: string;
  sizeBytes: number;
  multipart: boolean;
};

export type R2ObjectResult = {
  bytes: Buffer;
  contentType: string | undefined;
  sizeBytes: number;
};

/**
 * Upload a file to Cloudflare R2. Automatically uses multipart for files >100MB.
 * Returns null if R2 is not configured.
 */
export async function uploadToR2(params: {
  bytes: Buffer;
  key: string;
  contentType: string;
  onProgress?: (uploaded: number, total: number) => void;
}): Promise<R2UploadResult | null> {
  const client = getR2Client();
  if (!client) return null;

  const { bytes, key, contentType, onProgress } = params;

  if (bytes.length > MULTIPART_THRESHOLD) {
    console.log(
      `[R2] Multipart upload: ${key} (${(bytes.length / 1024 / 1024).toFixed(1)}MB, ${Math.ceil(bytes.length / CHUNK_SIZE)} chunks)`,
    );
    await multipartUpload(client, key, bytes, contentType, onProgress);
  } else {
    console.log(`[R2] Simple upload: ${key} (${(bytes.length / 1024 / 1024).toFixed(1)}MB)`);
    await putObject(client, key, bytes, contentType);
  }

  return {
    provider: "r2",
    key,
    sizeBytes: bytes.length,
    multipart: bytes.length > MULTIPART_THRESHOLD,
  };
}

/**
 * Generate a presigned download URL (valid for 1 hour by default).
 */
export async function getR2DownloadUrl(
  key: string,
  expiresIn = 3600,
): Promise<string | null> {
  const client = getR2Client();
  if (!client) return null;

  return getSignedUrl(
    client,
    new GetObjectCommand({ Bucket: BUCKET, Key: key }),
    { expiresIn },
  );
}

/**
 * Read an object from R2 into a Buffer for server-side processing.
 */
export async function getR2ObjectBuffer(key: string): Promise<R2ObjectResult | null> {
  const client = getR2Client();
  if (!client) return null;

  const response = await client.send(
    new GetObjectCommand({ Bucket: BUCKET, Key: key }),
  );

  if (!response.Body) return null;

  const byteArray = await response.Body.transformToByteArray();
  return {
    bytes: Buffer.from(byteArray),
    contentType: response.ContentType,
    sizeBytes: response.ContentLength ?? byteArray.length,
  };
}

/**
 * Generate a presigned upload URL for client-side direct upload.
 * The client PUTs the file directly to R2, bypassing our server entirely.
 * This is the best approach for multi-GB files.
 */
export async function getR2PresignedUploadUrl(
  key: string,
  contentType: string,
  expiresIn = 3600,
): Promise<string | null> {
  const client = getR2Client();
  if (!client) return null;

  return getSignedUrl(
    client,
    new PutObjectCommand({
      Bucket: BUCKET,
      Key: key,
      ContentType: contentType,
    }),
    { expiresIn },
  );
}

/**
 * Check if a file exists in R2.
 */
export async function r2FileExists(key: string): Promise<boolean> {
  const client = getR2Client();
  if (!client) return false;

  try {
    await client.send(new HeadObjectCommand({ Bucket: BUCKET, Key: key }));
    return true;
  } catch {
    return false;
  }
}

/**
 * Delete a file from R2.
 */
export async function deleteFromR2(key: string): Promise<boolean> {
  const client = getR2Client();
  if (!client) return false;

  try {
    await client.send(new DeleteObjectCommand({ Bucket: BUCKET, Key: key }));
    return true;
  } catch {
    return false;
  }
}

/**
 * Check if R2 is configured and available.
 */
export function isR2Configured(): boolean {
  return !!(
    ACCOUNT_ID &&
    process.env.R2_ACCESS_KEY_ID &&
    process.env.R2_SECRET_ACCESS_KEY
  );
}
