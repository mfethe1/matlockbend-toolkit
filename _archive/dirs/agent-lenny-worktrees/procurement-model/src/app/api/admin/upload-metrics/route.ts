import { NextResponse } from 'next/server'
import { getUploadSummary } from '@/lib/upload-audit'
import { createClient } from '@/utils/supabase/server'
import { isAllowedAdmin } from '@/lib/admin-auth'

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
    const hours = Number(url.searchParams.get('hours') ?? '24')
    const summary = await getUploadSummary(Number.isFinite(hours) ? hours : 24)
    return NextResponse.json(summary)
  } catch (error) {
    console.error('[UploadMetrics] Error:', error)
    return NextResponse.json({
      windowHours: 24,
      uploads: 0,
      uniqueUploaders: 0,
      recent: [],
      degraded: true,
      reason: 'Upload metrics database unavailable',
    })
  }
}
