# BuildBid 2.0 — Trade-Aware Heuristic Sets & Validation Rules
**Author:** Rosie (Agent C — Research/Analytics)
**Date:** 2026-03-22
**Source:** Agent inbox task from Lenny, BuildBid 2.0 PRD

---

## 1. Trade-Aware Heuristic Matrix

### PLUMBING
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| Rough-in before finish work | BLOCKER | Any finish trade scheduled before rough-in complete | Block + require plumbing rough-in sign-off |
| Water test before close-in | BLOCKER | Drywall/insulation before pressure test | Block + require inspection pass |
| Trenching before slab pour | BLOCKER | Concrete pour without underground rough-in | Block |
| Water heater sizing mismatch | WARNING | Unit size < calculated fixture load | Warn + flag for engineer review |
| Fixture count vs pipe diameter | CONFIDENCE_PENALTY | Fixture count suggests undersized main | -15% confidence on bid |
| Underground before backfill | BLOCKER | Backfill without underground final approval | Block |

### ELECTRICAL
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| Rough-in before insulation | BLOCKER | Insulation / drywall before rough-in sign-off | Block |
| Panel sizing vs load calc | WARNING | Calculated load > 80% of panel capacity | Warn + flag for upsizing |
| Conduit before slab pour | BLOCKER | Slab work without conduit/stub-outs confirmed | Block |
| AFCI/GFCI requirements by zone | WARNING | Bedroom/kitchen/bath circuits not flagged for protection | Warn |
| Service entrance before meter socket | BLOCKER | Meter socket before utility approval on service entrance | Block |
| Low voltage rough-in timing | WARNING | AV/structured wiring scheduled after drywall | Warn + resequence suggestion |

### HVAC
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| Ductwork before drywall | BLOCKER | Drywall before duct rough-in | Block |
| Equipment sizing vs Manual J | WARNING | Equipment tonnage doesn't match calculated heat load | Warn + flag for engineer |
| Refrigerant line access | WARNING | Refrigerant lines inaccessible post-close-in | Warn |
| Combustion air for gas equipment | BLOCKER | Gas furnace/boiler without verified combustion air path | Block |
| Condensate drain slope | WARNING | Drain run without confirmed positive pitch | Warn |
| Fresh air / ERV before occupancy | WARNING | Occupancy without ventilation system commissioned | Warn |

### STRUCTURAL
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| Foundation before framing | BLOCKER | Framing without foundation cure/inspection | Block |
| Engineer stamp required | BLOCKER | Structural modifications without PE stamp | Block |
| Hold-down before shear wall | BLOCKER | Shear wall without hold-down hardware | Block |
| Beam sizing for span | WARNING | Span > 12 ft without engineered beam | Warn |
| Lateral load path | BLOCKER | Remodel disconnects lateral load path | Block + require structural review |
| Soil bearing capacity | WARNING | Foundation on fill/unknown soil without geotech | Warn + -20% confidence |

### FRAMING
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| Foundation cure before framing | BLOCKER | Framing start <7 days after pour | Block |
| Rough-in MEP before close-in | BLOCKER | Sheathing/drywall before MEP rough-in sign-off | Block |
| Headers over all openings | WARNING | Window/door opening without confirmed header | Warn |
| Fire blocking at floors | WARNING | Multi-story without fire blocking confirmed | Warn |
| Sheathing before roofing | BLOCKER | Roofing without sheathing complete | Block |
| Framing inspection before MEP | WARNING | MEP rough-in without framing inspection | Warn |

### DRYWALL / FINISHES
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| All rough-ins before hang | BLOCKER | Drywall hang without MEP sign-offs | Block |
| Moisture barrier in wet areas | BLOCKER | Tile/finish without moisture barrier confirmed | Block |
| Tape/mud before paint | BLOCKER | Paint before tape/mud dry time | Block |
| Flooring after paint | WARNING | Hard flooring before paint (risk of drips) | Warn |
| Cabinet installation before countertops | BLOCKER | Countertop template without cabinets level/secure | Block |
| Trim after paint vs before | WARNING | Trim sequence mismatch vs specified method | Warn |

### HARDSCAPE / CIVIL
| Heuristic | Type | Trigger Condition | Action |
|-----------|------|-------------------|--------|
| Utilities before hardscape | BLOCKER | Concrete/pavers over uninstalled utilities | Block |
| Grade away from foundation | WARNING | Final grade slopes toward foundation | Warn + -25% confidence |
| Permit for retaining walls >4ft | BLOCKER | Retaining wall >4 ft without permit | Block |
| Drainage before paving | BLOCKER | Paving without drainage confirmed | Block |
| Compaction before pour | BLOCKER | Concrete pour without compaction test | Block |
| Utility locates before excavation | BLOCKER | Excavation without 811 confirm | Block |

---

## 2. Context + Geometry Risk Rules

### Pond / Grade / Water Proximity
| Rule | Trigger | Severity | Action |
|------|---------|----------|--------|
| Structure within 50 ft of water body | Pond/lake proximity detected | HIGH | Flag for drainage + foundation uplift review |
| Negative grade toward structure | Grade analysis shows inflow | HIGH | Warn + require civil remediation |
| Basement on high water table | Soil/location suggests high WT | HIGH | Block basement finish until waterproofing confirmed |
| Crawl space moisture barrier | Crawl space without vapor barrier | MEDIUM | Warn |
| Swale redirection | Hardscape closes existing swale | HIGH | Block + require civil re-routing |

### Interior / Sensitive Finish Zones
| Rule | Trigger | Severity | Action |
|------|---------|----------|--------|
| Wet trade proximity to millwork | Plumbing work within 6 ft of custom millwork | MEDIUM | Warn + schedule offset required |
| Moisture-generating work near finishes | Concrete/stucco/tile grouting near installed finish surfaces | HIGH | Warn + plastic protection required |
| Dust-generating trades near HVAC intakes | Sanding/demo near air handler | MEDIUM | Warn + filter change required |

### Near-Surface Utility Overlap
| Rule | Trigger | Severity | Action |
|------|---------|----------|--------|
| Gas and electrical within 12 inches | Parallel runs detected | HIGH | Block + require separation |
| Water line over electrical panel | Supply line above panel | CRITICAL | Block immediately |
| Sewer and water supply crossing | Crossing without protective sleeve | HIGH | Block |
| Buried utility without locate | Excavation in unmarked zone | CRITICAL | Block |

### Impossible Path Rules
| Rule | Trigger | Severity | Action |
|------|---------|----------|--------|
| Duct run requires structural penetration | Path crosses beam/joist without accommodation | HIGH | Block + require structural approval |
| Drain run uphill | Gravity drain run with no positive pitch | CRITICAL | Block — impossible without pump |
| Conduit bend radius exceeded | EMT/conduit path requires >360° total bends | HIGH | Block — require junction box |
| Stack height conflicts with ceiling | Stack would penetrate finished ceiling | HIGH | Warn + resequence or reroute |

---

## 3. Validation Output Model

```typescript
interface ValidationFinding {
  findingCode: string;         // e.g. "PLUMB-001", "STRUCT-004"
  severity: "BLOCKER" | "WARNING" | "CONFIDENCE_PENALTY" | "CRITICAL";
  trade: string;               // "plumbing" | "electrical" | "hvac" | etc.
  description: string;         // Human-readable finding description
  dependencyMissing: string | null;  // What predecessor is missing, if any
  suggestedFix: string;        // Actionable remediation step
  confidenceImpact: number;    // 0.0 to -1.0 (0 = no impact, -1.0 = disqualify bid)
  affectedLineItems: string[]; // Line item IDs impacted
  requiresHumanReview: boolean;
}
```

Example output:
```json
{
  "findingCode": "PLUMB-001",
  "severity": "BLOCKER",
  "trade": "plumbing",
  "description": "Drywall hang scheduled before plumbing rough-in inspection sign-off",
  "dependencyMissing": "Plumbing rough-in inspection — required before close-in",
  "suggestedFix": "Move drywall start date to 3 business days after plumbing inspection pass",
  "confidenceImpact": 0,
  "affectedLineItems": ["LI-0045", "LI-0046"],
  "requiresHumanReview": false
}
```

---

## 4. Unit Tests — 10 High-Value Cases

```typescript
describe("BuildBid Trade Heuristics", () => {

  test("PLUMB-001: blocks drywall scheduled before rough-in", () => {
    const estimate = mockEstimate({
      lineItems: [roughIn("plumbing", day(5)), drywall(day(3))]
    });
    const findings = validateSequence(estimate);
    expect(findings).toContainFinding("PLUMB-001", "BLOCKER");
  });

  test("ELEC-001: blocks drywall scheduled before electrical rough-in", () => {
    const estimate = mockEstimate({
      lineItems: [roughIn("electrical", day(6)), drywall(day(4))]
    });
    const findings = validateSequence(estimate);
    expect(findings).toContainFinding("ELEC-001", "BLOCKER");
  });

  test("STRUCT-001: blocks framing without foundation inspection", () => {
    const estimate = mockEstimate({
      lineItems: [foundation(day(1)), framing(day(2))]  // <7 days
    });
    const findings = validateSequence(estimate);
    expect(findings).toContainFinding("STRUCT-001", "BLOCKER");
  });

  test("HVAC-001: warns on equipment undersized vs sq footage", () => {
    const estimate = mockEstimate({
      sqFt: 3200,
      lineItems: [hvacEquipment({ tonnage: 2 })]  // undersized
    });
    const findings = validateSizing(estimate);
    expect(findings).toContainFinding("HVAC-002", "WARNING");
  });

  test("CIVIL-001: blocks excavation without utility locate", () => {
    const estimate = mockEstimate({
      lineItems: [excavation({ utilityLocateConfirmed: false })]
    });
    const findings = validateSequence(estimate);
    expect(findings).toContainFinding("CIVIL-001", "CRITICAL");
  });

  test("GEO-001: warns on structure within 50ft of water body", () => {
    const estimate = mockEstimate({
      siteContext: { nearbyWaterBody: true, distanceFt: 40 }
    });
    const findings = validateContext(estimate);
    expect(findings).toContainFinding("GEO-001", "HIGH");
  });

  test("UTIL-001: blocks water line routed above electrical panel", () => {
    const estimate = mockEstimate({
      routingPaths: [{ type: "supply-water", passesOver: "electrical-panel" }]
    });
    const findings = validateRouting(estimate);
    expect(findings).toContainFinding("UTIL-001", "CRITICAL");
  });

  test("PLUMB-003: marks impossible drain run with no pitch", () => {
    const estimate = mockEstimate({
      lineItems: [drainRun({ pitchInchesPerFoot: 0, hasEjectPump: false })]
    });
    const findings = validateRouting(estimate);
    expect(findings).toContainFinding("PLUMB-DRAIN-001", "CRITICAL");
  });

  test("FINISH-001: confidence penalty for structure on fill soil without geotech", () => {
    const estimate = mockEstimate({
      siteContext: { soilType: "fill", geotechReportPresent: false }
    });
    const findings = validateContext(estimate);
    const finding = findings.find(f => f.findingCode === "STRUCT-SOIL-001");
    expect(finding?.confidenceImpact).toBeLessThanOrEqual(-0.2);
  });

  test("FRAME-001: no findings for fully sequenced compliant estimate", () => {
    const estimate = buildCompliantEstimate();  // all predecessors satisfied
    const findings = validateSequence(estimate);
    expect(findings.filter(f => f.severity === "BLOCKER")).toHaveLength(0);
  });

});
```

---

## DID / NEXT / NEED

**DID:** Drafted complete trade-aware heuristic matrix (7 trades), context/geometry risk rules (4 categories), validation output model (TypeScript interface + JSON example), and 10 high-value unit tests.

**NEXT:** Handoff to BuildBid dev agent for implementation. Mack or Lenny to wire into the line-item validator. Rosie can extend with cost impact weights if needed.

**NEED:** Nothing blocking.
