export const MAX_SERVER_UPLOAD_BYTES = 500 * 1024 * 1024; // 500MB total request payload
export const MAX_SERVER_FILE_BYTES = 200 * 1024 * 1024; // 200MB per file when server receives raw files
export const MAX_DIRECT_UPLOAD_BYTES = 500 * 1024 * 1024; // 500MB per file via presigned direct upload
export const LARGE_FILE_THRESHOLD_BYTES = 50 * 1024 * 1024; // files above this use direct upload path

export type DirectUploadRef = {
  key: string;
  uploadId: string;
  fileName: string;
};

export function isDirectUploadOwnedByUser(userId: string, direct: DirectUploadRef): boolean {
  const userPrefix = `${userId}/`;
  if (!direct.key.startsWith(userPrefix)) return false;

  const keyTail = direct.key.slice(userPrefix.length);
  return keyTail.startsWith(`${direct.uploadId}-`);
}

export function parseDirectUploads(raw: FormDataEntryValue | null): DirectUploadRef[] {
  if (typeof raw !== "string" || !raw.trim()) return [];

  try {
    const parsed = JSON.parse(raw) as unknown;
    if (!Array.isArray(parsed)) return [];

    return parsed
      .filter((item): item is DirectUploadRef => {
        if (!item || typeof item !== "object") return false;
        const candidate = item as Partial<DirectUploadRef>;
        return !!candidate.key && !!candidate.uploadId && !!candidate.fileName;
      })
      .map((item) => ({
        key: item.key,
        uploadId: item.uploadId,
        fileName: item.fileName,
      }));
  } catch {
    return [];
  }
}
