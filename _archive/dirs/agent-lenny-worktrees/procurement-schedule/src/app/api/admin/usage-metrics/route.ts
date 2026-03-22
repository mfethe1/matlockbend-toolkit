import { NextResponse } from 'next/server'
import { createClient } from '@/utils/supabase/server'
import { isAllowedAdmin } from '@/lib/admin-auth'
import { getUsageSummary } from '@/lib/usage-audit'

export async function GET(request: Request) {
  const supabase = await createClient()
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser()

  if (authError || !user) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  }

  if (!isAllowedAdmin({ id: user.id, email: user.email })) {
    return NextResponse.json({ error: 'Forbidden' }, { status: 403 })
  }

  try {
    const url = new URL(request.url)
    const hours = Number(url.searchParams.get('hours') ?? '168')
    const limit = Number(url.searchParams.get('limit') ?? '50')
    const summary = await getUsageSummary(Number.isFinite(hours) ? hours : 168, Number.isFinite(limit) ? limit : 50)
    return NextResponse.json(summary)
  } catch (error) {
    console.error('[UsageMetrics] Error:', error)
    return NextResponse.json({
      windowHours: 168,
      totals: { events: 0, successes: 0, blocked: 0, signedIn: 0, anonymous: 0 },
      byRoute: [],
      recent: [],
      degraded: true,
      reason: 'Usage metrics database unavailable',
    })
  }
}
