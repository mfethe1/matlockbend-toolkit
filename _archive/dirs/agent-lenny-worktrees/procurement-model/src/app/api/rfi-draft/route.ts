import { NextResponse } from 'next/server'
import { createClient } from '@/utils/supabase/server'

type Conflict = {
  trade?: string
  drawingValue?: string
  specValue?: string
  note?: string
}

export async function POST(request: Request) {
  try {
    const supabase = await createClient()
    const { data: { user }, error: authError } = await supabase.auth.getUser()

    if (authError || !user) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const body = await request.json()
    const projectName = body?.projectName || 'Untitled Project'
    const conflicts: Conflict[] = Array.isArray(body?.conflicts) ? body.conflicts : []

    const lines = conflicts.length
      ? conflicts
          .map(
            (c, i) =>
              `${i + 1}. ${c.trade || 'Scope item'} — Drawing: ${c.drawingValue || 'N/A'} | Spec: ${c.specValue || 'N/A'}${c.note ? ` | Note: ${c.note}` : ''}`
          )
          .join('\n')
      : 'No explicit conflicts provided; request confirmation of latest requirements and scope exclusions.'

    const draft = `Subject: RFI – Scope Clarification Request for ${projectName}

Hello Architect/Engineer Team,

We are preparing our bid and identified potential scope/spec inconsistencies requiring clarification:

${lines}

Please confirm the governing requirement for each item, including any addendum references and whether work is NIC (Not In Contract) or by others.

Thank you,
BuildBid Estimating Team`

    return NextResponse.json({ draft })
  } catch (error) {
    console.error('[RFI Draft] Error:', error)
    return NextResponse.json({ error: 'Failed to generate RFI draft' }, { status: 500 })
  }
}
