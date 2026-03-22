import type { Estimate } from '@/types/estimate'

export type ReviewFinding = {
  severity: 'critical' | 'warning' | 'info'
  code: string
  message: string
}

export type ReviewResult = {
  approved: boolean
  score: number
  findings: ReviewFinding[]
  summary: string
}

export function reviewEstimate(estimate: Estimate, location = 'National Average'): ReviewResult {
  const findings: ReviewFinding[] = []

  const totalSF = estimate.rooms.reduce((s, r) => s + r.area, 0)
  const psf = totalSF > 0 ? estimate.total / totalSF : 0

  const band = getBand(location)
  if (psf < band.min) {
    findings.push({
      severity: 'critical',
      code: 'LOW_PSF',
      message: `Total $/SF (${psf.toFixed(2)}) is below expected minimum (${band.min}).`,
    })
  } else if (psf > band.max) {
    findings.push({
      severity: 'warning',
      code: 'HIGH_PSF',
      message: `Total $/SF (${psf.toFixed(2)}) is above expected max (${band.max}).`,
    })
  }

  const lowConfidence = estimate.lineItems.filter((i) => i.confidence < 0.85)
  if (lowConfidence.length > 0) {
    findings.push({
      severity: 'warning',
      code: 'LOW_CONFIDENCE_ITEMS',
      message: `${lowConfidence.length} line items below 85% confidence require manual verification.`,
    })
  }

  const zeroButMaterial = estimate.lineItems.filter(
    (i) => i.totalCost === 0 && /(concrete|curb|sidewalk|earthwork|framing)/i.test(i.description + ' ' + i.category)
  )
  if (zeroButMaterial.length > 0) {
    findings.push({
      severity: 'warning',
      code: 'ZERO_COST_SCOPE',
      message: `${zeroButMaterial.length} material/scope items are zero-cost; confirm NIC/by-others status.`,
    })
  }

  const critical = findings.filter((f) => f.severity === 'critical').length
  const warning = findings.filter((f) => f.severity === 'warning').length
  const score = Math.max(0, 100 - critical * 35 - warning * 10)
  const approved = critical === 0 && score >= 75

  return {
    approved,
    score,
    findings,
    summary: approved
      ? `Estimate passed automated review (${score}/100).`
      : `Estimate blocked by reviewer (${score}/100). Resolve findings before export.`,
  }
}

function getBand(location: string) {
  if (/new york|san francisco|boston|seattle|dc/i.test(location)) {
    return { min: 180, max: 380 }
  }
  if (/midwest|indiana|ohio|kentucky/i.test(location)) {
    return { min: 120, max: 300 }
  }
  return { min: 130, max: 330 }
}
