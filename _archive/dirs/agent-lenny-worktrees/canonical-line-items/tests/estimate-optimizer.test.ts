import { describe, expect, it } from 'vitest'
import { generateEstimate } from '../src/lib/estimate-engine'
import type { ExtractionResult } from '../src/lib/extraction'

const extraction: ExtractionResult = {
  rooms: [
    { name: 'Room A', area_sf: 500, perimeter_lf: 90, doors: 1, windows: 2, room_type: 'living' },
    { name: 'Room B', area_sf: 400, perimeter_lf: 80, doors: 1, windows: 1, room_type: 'kitchen' },
  ],
  materials_noted: ['Concrete sidewalk by others', 'NIC at site perimeter'],
  overall_dimensions: 'Test Project',
  specs: ['General notes'],
}

describe('estimate optimizer guards', () => {
  it('adds risk contingency line item', () => {
    const estimate = generateEstimate(extraction, { markup: 20, location: 'National Average' })
    expect(estimate.lineItems.some((i) => i.category === 'Risk')).toBe(true)
  })

  it('flags exclusion scope items for review', () => {
    const estimate = generateEstimate(extraction, { markup: 20, location: 'National Average' })
    const flagged = estimate.lineItems.filter((i) => i.needsReview)
    expect(flagged.length).toBeGreaterThan(0)
  })
})
