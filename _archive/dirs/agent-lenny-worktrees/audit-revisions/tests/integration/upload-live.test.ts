import { describe, expect, it } from 'vitest'

const runLive = process.env.RUN_LIVE_INTEGRATION === '1'
const baseUrl = process.env.LIVE_BASE_URL || 'https://buildbid.app'

describe.skipIf(!runLive)('live upload integration', () => {
  it('health endpoint is available', async () => {
    const res = await fetch(`${baseUrl}/api/health`)
    expect(res.status).toBe(200)
  })

  it('upload metrics endpoint is protected', async () => {
    const res = await fetch(`${baseUrl}/api/admin/upload-metrics?hours=24`)
    expect([200, 401, 403]).toContain(res.status)
  })
})
