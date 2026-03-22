import { describe, expect, it } from 'vitest'
import { reviewEstimate } from '../src/lib/estimate-reviewer'

const estimate = {
  id: '1',
  projectName: 'Test',
  createdAt: new Date().toISOString(),
  status: 'review',
  rooms: [{ id: 'r1', name: 'Room', area: 1000, perimeter: 120, doors: 2, windows: 4 }],
  lineItems: [
    {
      id: 'l1',
      category: 'Concrete',
      description: 'Concrete sidewalk',
      quantity: 100,
      unit: 'SF',
      unitCost: 1,
      totalCost: 100,
      confidence: 0.8,
      source: 'ai',
    },
  ],
  subtotal: 100,
  markup: 20,
  total: 120,
  confidence: 0.8,
  lowRange: 100,
  highRange: 140,
  blueprintUrl: '',
} as const

describe('estimate reviewer', () => {
  it('blocks implausibly low $/SF', () => {
    const result = reviewEstimate(estimate as any, 'National Average')
    expect(result.approved).toBe(false)
    expect(result.findings.some((f) => f.code === 'LOW_PSF')).toBe(true)
  })
})
