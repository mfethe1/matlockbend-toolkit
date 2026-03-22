import { NextResponse } from 'next/server'
import { reviewEstimate } from '@/lib/estimate-reviewer'

export async function POST(request: Request) {
  try {
    const body = await request.json()
    const estimate = body?.estimate
    const location = body?.location || 'National Average'

    if (!estimate) {
      return NextResponse.json({ error: 'estimate payload required' }, { status: 400 })
    }

    const result = reviewEstimate(estimate, location)
    return NextResponse.json(result)
  } catch (error) {
    console.error('[ReviewEstimate] Error:', error)
    return NextResponse.json({ error: 'Failed to review estimate' }, { status: 500 })
  }
}
