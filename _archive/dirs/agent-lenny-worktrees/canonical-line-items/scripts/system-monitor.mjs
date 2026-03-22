/* eslint-disable no-console */
const baseUrl = process.env.MONITOR_BASE_URL || process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000'
const intervalMs = Number(process.env.MONITOR_INTERVAL_MS || '60000')

const checks = [
  { path: '/api/health', expected: [200] },
  { path: '/login', expected: [200] },
  { path: '/upload', expected: [200, 302, 307] },
  { path: '/api/admin/upload-metrics?hours=24', expected: [200] },
]

async function checkOne(check) {
  const { path, expected } = check
  const start = Date.now()
  try {
    const res = await fetch(new URL(path, baseUrl), { redirect: 'manual' })
    const ms = Date.now() - start
    return { path, ok: expected.includes(res.status), status: res.status, ms, expected }
  } catch (error) {
    return { path, ok: false, status: 'ERR', ms: Date.now() - start, error: String(error), expected }
  }
}

async function runOnce() {
  const results = await Promise.all(checks.map(checkOne))
  const failed = results.filter((r) => !r.ok)
  const stamp = new Date().toISOString()

  for (const r of results) {
    console.log(`[${stamp}] ${r.path} -> ${r.status} (${r.ms}ms)${r.error ? ` ${r.error}` : ''}`)
  }

  if (failed.length > 0) {
    console.error(`[${stamp}] monitor: FAIL ${failed.length}/${results.length}`)
    process.exitCode = 1
  } else {
    console.log(`[${stamp}] monitor: PASS ${results.length}/${results.length}`)
  }
}

if (process.env.MONITOR_ONCE === '1') {
  await runOnce()
  process.exit(process.exitCode ?? 0)
}

console.log(`Starting system monitor for ${baseUrl} every ${intervalMs}ms`)
await runOnce()
setInterval(runOnce, intervalMs)
