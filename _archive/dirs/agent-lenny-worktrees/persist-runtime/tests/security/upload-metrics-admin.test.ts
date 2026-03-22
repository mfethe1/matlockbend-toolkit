import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@/utils/supabase/server', () => ({
  createClient: vi.fn(),
}))

vi.mock('@/lib/upload-audit', () => ({
  getUploadSummary: vi.fn(),
}))

import { GET } from '@/app/api/admin/upload-metrics/route'
import { createClient } from '@/utils/supabase/server'
import { getUploadSummary } from '@/lib/upload-audit'

describe('GET /api/admin/upload-metrics', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    delete process.env.ADMIN_EMAILS
    delete process.env.UPLOAD_METRICS_ADMIN_EMAILS
    delete process.env.ADMIN_USER_IDS
    delete process.env.UPLOAD_METRICS_ADMIN_USER_IDS
  })

  it('returns 401 when unauthenticated', async () => {
    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: null }, error: new Error('no session') }) },
    } as any)

    const res = await GET(new Request('http://localhost/api/admin/upload-metrics?hours=24'))
    expect(res.status).toBe(401)
  })

  it('returns 403 for authenticated non-admin', async () => {
    process.env.ADMIN_EMAILS = 'admin@buildbid.app'

    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u1', email: 'user@buildbid.app' } }, error: null }) },
    } as any)

    const res = await GET(new Request('http://localhost/api/admin/upload-metrics?hours=24'))
    expect(res.status).toBe(403)
    expect(vi.mocked(getUploadSummary)).not.toHaveBeenCalled()
  })

  it('returns metrics for admin email allowlist', async () => {
    process.env.UPLOAD_METRICS_ADMIN_EMAILS = 'admin@buildbid.app'

    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u-admin', email: 'admin@buildbid.app' } }, error: null }) },
    } as any)

    vi.mocked(getUploadSummary).mockResolvedValue({
      windowHours: 24,
      uploads: 2,
      uniqueUploaders: 2,
      recent: [{ user_email: 'a***@buildbid.app', file_name: '[redacted].pdf' }],
    } as any)

    const res = await GET(new Request('http://localhost/api/admin/upload-metrics?hours=24'))
    const json = await res.json()

    expect(res.status).toBe(200)
    expect(getUploadSummary).toHaveBeenCalledWith(24)
    expect(json.recent[0].user_email).toBe('a***@buildbid.app')
  })
})
