import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@/utils/supabase/server', () => ({
  createClient: vi.fn(),
}))

vi.mock('@/lib/usage-audit', () => ({
  getUsageSummary: vi.fn(),
}))

import { GET } from '@/app/api/admin/usage-metrics/route'
import { createClient } from '@/utils/supabase/server'
import { getUsageSummary } from '@/lib/usage-audit'

describe('GET /api/admin/usage-metrics', () => {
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

    const res = await GET(new Request('http://localhost/api/admin/usage-metrics?hours=24'))
    expect(res.status).toBe(401)
  })

  it('returns 403 for authenticated non-admin', async () => {
    process.env.ADMIN_EMAILS = 'admin@buildbid.app'

    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u1', email: 'user@buildbid.app' } }, error: null }) },
    } as any)

    const res = await GET(new Request('http://localhost/api/admin/usage-metrics?hours=24'))
    expect(res.status).toBe(403)
    expect(vi.mocked(getUsageSummary)).not.toHaveBeenCalled()
  })

  it('returns usage metrics for allowlisted admins', async () => {
    process.env.ADMIN_USER_IDS = 'u-admin'

    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: 'u-admin', email: 'ops@buildbid.app' } }, error: null }) },
    } as any)

    vi.mocked(getUsageSummary).mockResolvedValue({
      windowHours: 24,
      totals: { events: 3, successes: 2, blocked: 1, signedIn: 2, anonymous: 1 },
      byRoute: [{ route: '/api/demo', events: 2, successes: 1, blocked: 1 }],
      recent: [{ id: 'evt-1', route: '/api/demo', user_email: 'o***@buildbid.app' }],
    } as any)

    const res = await GET(new Request('http://localhost/api/admin/usage-metrics?hours=24&limit=10'))
    const json = await res.json()

    expect(res.status).toBe(200)
    expect(getUsageSummary).toHaveBeenCalledWith(24, 10)
    expect(json.totals.events).toBe(3)
    expect(json.byRoute[0].route).toBe('/api/demo')
  })
})
