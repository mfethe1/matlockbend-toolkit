import { describe, expect, it } from 'vitest'

const runRls = process.env.RUN_RLS_TESTS === '1'
const baseUrl = process.env.LIVE_BASE_URL || 'https://buildbid.app'

describe.skipIf(!runRls)('security / role / tenant matrix', () => {
  it('redirects anonymous user away from dashboard', async () => {
    const res = await fetch(`${baseUrl}/dashboard`, { redirect: 'manual' })
    expect([302, 307]).toContain(res.status)
  })

  it('redirects anonymous user away from upload page', async () => {
    const res = await fetch(`${baseUrl}/upload`, { redirect: 'manual' })
    expect([302, 307]).toContain(res.status)
  })

  it('does not allow autonomous submission endpoint (safety hard-stop)', async () => {
    const res = await fetch(`${baseUrl}/api/submit-bid`, { method: 'POST' })
    expect([404, 405]).toContain(res.status)
  })
})
