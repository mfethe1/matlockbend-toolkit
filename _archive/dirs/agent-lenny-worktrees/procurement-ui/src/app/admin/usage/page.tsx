'use client'

import { useEffect, useState } from 'react'

type UsagePayload = {
  windowHours: number
  totals: {
    events: number
    successes: number
    blocked: number
    signedIn: number
    anonymous: number
  }
  byRoute: Array<{
    route: string
    events: number
    successes: number
    blocked: number
  }>
  recent: Array<{
    id: string
    route: string
    event_name: string
    status_code: number
    success: boolean
    blocked: boolean
    estimate_id: string | null
    user_email: string | null
    subscription_tier: string | null
    subscription_status: string | null
    payment_status: string | null
    raw_input: any
    upload_refs: any
    generated_output: any
    created_at: string
  }>
  error?: string
}

export default function AdminUsagePage() {
  const [payload, setPayload] = useState<UsagePayload | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    fetch('/api/admin/usage-metrics?hours=168&limit=50')
      .then(async (res) => {
        const json = await res.json()
        if (!res.ok) {
          throw new Error(json?.error || 'Failed to load usage telemetry')
        }
        if (!cancelled) setPayload(json)
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load usage telemetry')
      })

    return () => {
      cancelled = true
    }
  }, [])

  return (
    <main className="min-h-screen bg-slate-950 text-white px-6 py-10">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="space-y-2">
          <p className="text-xs uppercase tracking-[0.3em] text-blue-300">Admin</p>
          <h1 className="text-4xl font-bold tracking-tight">Usage telemetry</h1>
          <p className="text-slate-400">Revenue guardrails, auth blocks, uploaded-file refs, and generated outputs for review.</p>
        </header>

        {error && (
          <div className="rounded-2xl border border-red-500/30 bg-red-500/10 px-5 py-4 text-red-200">
            {error}
          </div>
        )}

        {payload && (
          <>
            <section className="grid gap-4 md:grid-cols-5">
              {[
                ['Events', payload.totals.events],
                ['Successes', payload.totals.successes],
                ['Blocked', payload.totals.blocked],
                ['Signed in', payload.totals.signedIn],
                ['Anonymous', payload.totals.anonymous],
              ].map(([label, value]) => (
                <div key={String(label)} className="rounded-2xl border border-white/10 bg-white/5 p-5">
                  <p className="text-sm text-slate-400">{label}</p>
                  <p className="mt-2 text-3xl font-semibold">{value}</p>
                </div>
              ))}
            </section>

            <section className="rounded-2xl border border-white/10 bg-white/5 p-5">
              <h2 className="text-xl font-semibold">By route</h2>
              <div className="mt-4 overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-slate-400">
                    <tr>
                      <th className="pb-3 pr-4">Route</th>
                      <th className="pb-3 pr-4">Events</th>
                      <th className="pb-3 pr-4">Successes</th>
                      <th className="pb-3 pr-4">Blocked</th>
                    </tr>
                  </thead>
                  <tbody>
                    {payload.byRoute.map((row) => (
                      <tr key={row.route} className="border-t border-white/10">
                        <td className="py-3 pr-4 font-mono text-xs text-blue-200">{row.route}</td>
                        <td className="py-3 pr-4">{row.events}</td>
                        <td className="py-3 pr-4">{row.successes}</td>
                        <td className="py-3 pr-4">{row.blocked}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="rounded-2xl border border-white/10 bg-white/5 p-5">
              <h2 className="text-xl font-semibold">Recent generation events</h2>
              <div className="mt-4 space-y-4">
                {payload.recent.map((row) => (
                  <article key={row.id} className="rounded-2xl border border-white/10 bg-slate-900/80 p-4">
                    <div className="flex flex-wrap items-center gap-3 text-sm">
                      <span className="rounded-full bg-blue-500/15 px-3 py-1 font-mono text-blue-200">{row.route}</span>
                      <span className={`rounded-full px-3 py-1 ${row.success ? 'bg-emerald-500/15 text-emerald-200' : 'bg-amber-500/15 text-amber-200'}`}>
                        {row.success ? 'success' : row.blocked ? 'blocked' : 'failed'}
                      </span>
                      <span className="text-slate-400">{new Date(row.created_at).toLocaleString()}</span>
                    </div>
                    <div className="mt-3 grid gap-4 lg:grid-cols-3 text-sm">
                      <div>
                        <p className="text-slate-400">Actor</p>
                        <p>{row.user_email ?? 'anonymous'}</p>
                        <p className="text-slate-500">{row.subscription_tier ?? 'unknown'} · {row.subscription_status ?? 'unknown'} · {row.payment_status ?? 'unknown'}</p>
                      </div>
                      <div>
                        <p className="text-slate-400">Input</p>
                        <pre className="mt-1 whitespace-pre-wrap break-words text-xs text-slate-200">{JSON.stringify(row.raw_input, null, 2)}</pre>
                      </div>
                      <div>
                        <p className="text-slate-400">Uploads / Output</p>
                        <pre className="mt-1 whitespace-pre-wrap break-words text-xs text-slate-200">{JSON.stringify({ upload_refs: row.upload_refs, generated_output: row.generated_output }, null, 2)}</pre>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </section>
          </>
        )}
      </div>
    </main>
  )
}
