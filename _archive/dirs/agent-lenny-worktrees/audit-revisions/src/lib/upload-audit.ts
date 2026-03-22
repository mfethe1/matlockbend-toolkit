import pool from '@/lib/db'

export type UploadAuditRecord = {
  uploadId: string
  estimateId: string
  fileName: string
  mimeType: string
  fileSize: number
  storageProvider: 'r2' | 'supabase' | 'local'
  storagePath: string
  userId?: string | null
  userEmail?: string | null
}

let initPromise: Promise<void> | null = null

async function ensureUploadsTable() {
  if (!initPromise) {
    initPromise = (async () => {
      await pool.query(`
        CREATE TABLE IF NOT EXISTS upload_events (
          id UUID PRIMARY KEY,
          estimate_id UUID NOT NULL,
          user_id UUID NULL,
          user_email TEXT NULL,
          file_name TEXT NOT NULL,
          mime_type TEXT,
          file_size BIGINT NOT NULL,
          storage_provider TEXT NOT NULL,
          storage_path TEXT NOT NULL,
          created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX IF NOT EXISTS idx_upload_events_created_at ON upload_events(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_upload_events_user_email ON upload_events(user_email);
      `)
    })()
  }

  await initPromise
}

export function redactEmail(email?: string | null): string | null {
  if (!email) return null

  const [local, domain] = email.split('@')
  if (!local || !domain) return '[redacted-email]'

  const localPrefix = local.slice(0, 1)
  return `${localPrefix}***@${domain}`
}

export function redactFileName(fileName?: string | null): string {
  if (!fileName) return '[redacted-file]'

  const lastDot = fileName.lastIndexOf('.')
  const ext = lastDot > 0 ? fileName.slice(lastDot + 1).toLowerCase() : ''
  return ext ? `[redacted].${ext}` : '[redacted-file]'
}

export async function logUploadEvent(record: UploadAuditRecord) {
  await ensureUploadsTable()
  await pool.query(
    `
    INSERT INTO upload_events (
      id, estimate_id, user_id, user_email, file_name, mime_type, file_size, storage_provider, storage_path
    ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
    `,
    [
      record.uploadId,
      record.estimateId,
      record.userId ?? null,
      record.userEmail ?? null,
      record.fileName,
      record.mimeType,
      record.fileSize,
      record.storageProvider,
      record.storagePath,
    ]
  )
}

export async function getUploadSummary(hours = 24) {
  await ensureUploadsTable()
  const result = await pool.query(
    `
    SELECT
      COUNT(*)::int AS uploads,
      COUNT(DISTINCT COALESCE(user_email, user_id::text, 'anon'))::int AS unique_uploaders
    FROM upload_events
    WHERE created_at >= now() - ($1 || ' hours')::interval
    `,
    [String(hours)]
  )

  const latest = await pool.query(
    `
    SELECT id, estimate_id, user_email, file_name, storage_provider, created_at
    FROM upload_events
    ORDER BY created_at DESC
    LIMIT 20
    `
  )

  return {
    windowHours: hours,
    uploads: result.rows[0]?.uploads ?? 0,
    uniqueUploaders: result.rows[0]?.unique_uploaders ?? 0,
    recent: (latest.rows ?? []).map((row) => ({
      id: row.id,
      estimate_id: row.estimate_id,
      user_email: redactEmail(row.user_email),
      file_name: redactFileName(row.file_name),
      storage_provider: row.storage_provider,
      created_at: row.created_at,
    })),
  }
}
