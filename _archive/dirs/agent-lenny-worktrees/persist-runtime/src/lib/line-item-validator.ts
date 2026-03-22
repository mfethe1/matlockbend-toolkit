/**
 * Line Item Contextual Validator
 *
 * Critically evaluates each line item against:
 *   1. Project domain compatibility  (drywall on a civil site plan = ❌)
 *   2. Environmental context         (drywall near a pond = ❌)
 *   3. Engineering feasibility       (manholes without sewer pipe = ⚠️)
 *   4. Material/location logic       (indoor-only material in outdoor scope = ❌)
 *   5. Dependency graph              (roofing without framing = ⚠️)
 *   6. Quantity sanity               (10,000 LF of drywall for a 1,200 SF house = ❌)
 *
 * Returns a validated copy of each line item with detailed flags.
 */

import type { LineItem, LineItemValidationIssue } from "@/types/estimate";
import type { ExtractionResult } from "./extraction";

// Re-export for convenience
export type ValidationSeverity = "error" | "warning" | "info";
export type ValidatedLineItem = LineItem;
export type ValidationIssue = LineItemValidationIssue;

// ─── Domain-Material Compatibility Matrix ────────────────────────────────────

/**
 * Materials that should NEVER appear in a civil/site development project.
 * These are strictly interior/residential materials.
 */
const CIVIL_INCOMPATIBLE_MATERIALS = [
  // Finish materials — interior only
  { pattern: /\bdrywall\b|\bgypsum\s*board\b|\bsheetrock\b/i, label: "Drywall" },
  { pattern: /\bflooring\b|\bhardwood\b|\bcarpet\b|\bvinyl\s*plank\b|\btile\b.*floor/i, label: "Interior Flooring" },
  { pattern: /\binterior\s*paint\b|\bwall\s*paint\b|\bprimer\b.*interior/i, label: "Interior Paint" },
  { pattern: /\bcabinets?\b|\bcountertop\b|\bvanity\b/i, label: "Cabinetry" },
  { pattern: /\binsulation\b.*wall|\bwall\s*insulation\b|\bbatt\s*insulation\b/i, label: "Wall Insulation" },
  { pattern: /\btrim\b.*interior|\bbaseboard\b|\bcrown\s*molding\b/i, label: "Interior Trim" },
  { pattern: /\binterior\s*door\b|\bbifold\b|\bpocket\s*door\b/i, label: "Interior Door" },
  // HVAC — residential
  { pattern: /\bfurnace\b|\bair\s*handler\b|\bductwork\b.*residential|\bthermostat\b/i, label: "Residential HVAC" },
  // Plumbing — residential
  { pattern: /\btoilet\b|\bfaucet\b|\bbathtub\b|\bshower\s*pan\b|\bwater\s*heater\b.*residential/i, label: "Residential Plumbing Fixture" },
];

/**
 * Materials that should NEVER appear in a residential interior project.
 */
const RESIDENTIAL_INCOMPATIBLE_MATERIALS = [
  { pattern: /\bmanhole\b/i, label: "Manhole" },
  { pattern: /\bsanitary\s*sewer\b|\bsewer\s*main\b|\bsewer\s*line\b/i, label: "Sewer Main" },
  { pattern: /\bstorm\s*drain\b|\bcatch\s*basin\b|\binlet\b.*storm/i, label: "Storm Drain" },
  { pattern: /\bjack\s*[&and]*\s*bore\b|\bdirectional\s*drill\b/i, label: "Jack & Bore / HDD" },
  { pattern: /\bmaintenance\s*of\s*traffic\b|\bMOT\b|\btraffic\s*control\b/i, label: "Traffic Control" },
  { pattern: /\bpavement\s*marking\b|\bstreet\s*sign\b|\bpavement.*section\b/i, label: "Road Pavement Work" },
];

// ─── Environmental Context Rules ─────────────────────────────────────────────

/**
 * Materials that are inappropriate near/in water features or wet environments.
 */
const WATER_INCOMPATIBLE_MATERIALS = [
  {
    pattern: /\bdrywall\b|\bgypsum\b|\bsheetrock\b/i,
    label: "Drywall",
    reason: "Gypsum board disintegrates on contact with water and is a mold vector. Never used in outdoor, below-grade, or waterfront applications.",
    suggestion: "Use cement board, fiber cement, or treated structural panels for any moisture-exposed scope.",
  },
  {
    pattern: /\bcarpet\b|\bcarpeting\b/i,
    label: "Carpet",
    reason: "Carpet retains moisture, causes mold growth, and deteriorates rapidly in wet environments.",
    suggestion: "Use sealed concrete, porcelain tile, or waterproof LVP for areas near water.",
  },
  {
    pattern: /\bhardwood\s*floor/i,
    label: "Hardwood Flooring",
    reason: "Hardwood expands, warps, and delaminates when exposed to moisture or flooding.",
    suggestion: "Use waterproof engineered flooring or tile in moisture-prone areas.",
  },
  {
    pattern: /\bMDF\b|\bparticle\s*board\b/i,
    label: "MDF/Particle Board",
    reason: "MDF swells and disintegrates when wet — not suitable near ponds, drainage, or outdoor scope.",
    suggestion: "Use exterior-rated plywood or marine-grade materials.",
  },
  {
    pattern: /\buntreated\s*lumber\b|\buntreated\s*wood\b/i,
    label: "Untreated Lumber",
    reason: "Untreated wood rots quickly in wet or soil-contact applications.",
    suggestion: "Specify pressure-treated lumber (PT) for any ground-contact or outdoor framing.",
  },
];

/**
 * Keywords in project name/description suggesting water-adjacent scope.
 */
const WATER_CONTEXT_SIGNALS = [
  /\bpond\b/i, /\blake\b/i, /\bstream\b/i, /\bcreek\b/i, /\bwetland\b/i,
  /\bdetention\b/i, /\bretention\b/i, /\boutfall\b/i, /\bbankment\b/i,
  /\bfloodplain\b/i, /\briparian\b/i, /\bstormwater\b/i, /\bdrainage\b/i,
  /\bwaterfront\b/i, /\bbulkhead\b/i, /\bseawall\b/i,
];

// ─── Engineering Dependency Rules ────────────────────────────────────────────

interface DependencyRule {
  /** Item that requires the dependency */
  triggerPattern: RegExp;
  triggerLabel: string;
  /** What must also be present */
  requiredPattern: RegExp;
  requiredLabel: string;
  severity: ValidationSeverity;
  message: string;
}

const DEPENDENCY_RULES: DependencyRule[] = [
  // Sewer dependencies
  {
    triggerPattern: /\bsanitary\s*sewer\b|\bsewer\s*main\b/i,
    triggerLabel: "Sanitary Sewer Pipe",
    requiredPattern: /\bmanhole\b/i,
    requiredLabel: "Manholes",
    severity: "warning",
    message: "Sewer pipe was found but no manholes are in the estimate. Gravity sewer systems require manholes at every change in grade, pipe size, or alignment — typically every 300–400 LF.",
  },
  {
    triggerPattern: /\bmanhole\b/i,
    triggerLabel: "Manhole",
    requiredPattern: /\bsewer\b|\bstorm\s*drain\b|\butility\b/i,
    requiredLabel: "Pipe/Utility",
    severity: "warning",
    message: "Manholes found but no associated pipe/utility scope. Manholes serve as access points for gravity systems — standalone manholes suggest a missing pipe run.",
  },
  // Roofing dependencies
  {
    triggerPattern: /\broofing\b|\broof\s*shingle\b|\bmembrane\s*roof\b/i,
    triggerLabel: "Roofing",
    requiredPattern: /\bframing\b|\broof\s*framing\b|\brafter\b|\btruss\b/i,
    requiredLabel: "Roof Framing",
    severity: "warning",
    message: "Roofing material specified but no roof framing found. Shingles/membranes require a structural deck — missing framing suggests incomplete scope.",
  },
  // Concrete slab dependencies
  {
    triggerPattern: /\bconcrete\s*slab\b|\bslab.on.grade\b|\bfloor\s*slab\b/i,
    triggerLabel: "Concrete Slab",
    requiredPattern: /\bvapor\s*barrier\b|\bgravel\b.*base|\bcompacted\s*fill\b|\bsubgrade\b/i,
    requiredLabel: "Subgrade Prep / Vapor Barrier",
    severity: "info",
    message: "Concrete slab specified without subgrade prep or vapor barrier. Per ACI 302, slabs on grade require compacted subgrade and vapor retarder to prevent moisture intrusion.",
  },
  // Roads/paving dependencies
  {
    triggerPattern: /\basphalt\s*pav|\bpaving\b/i,
    triggerLabel: "Asphalt Paving",
    requiredPattern: /\baggregate\s*base\b|\bsubgrade\b|\bbase\s*course\b/i,
    requiredLabel: "Aggregate Base / Subgrade",
    severity: "warning",
    message: "Asphalt paving found but no aggregate base or subgrade prep. Proper pavement section requires compacted subgrade + aggregate base course before asphalt lift — omitting this causes premature failure.",
  },
  // Water main dependencies
  {
    triggerPattern: /\bwater\s*main\b/i,
    triggerLabel: "Water Main",
    requiredPattern: /\bgate\s*valve\b|\bfire\s*hydrant\b|\bwater\s*service\b/i,
    requiredLabel: "Gate Valves / Hydrants",
    severity: "info",
    message: "Water main installed without gate valves or fire hydrants. Per AWWA standards, gate valves should be placed every 500–800 LF and at all intersections for isolation.",
  },
  // Electrical panel dependencies  
  {
    triggerPattern: /\belectrical\s*panel\b|\bservice\s*entrance\b|\b200A\b|\b400A\b/i,
    triggerLabel: "Electrical Panel",
    requiredPattern: /\bground\s*rod\b|\bgrounding\b|\bsurge\b/i,
    requiredLabel: "Grounding System",
    severity: "info",
    message: "Electrical panel found without grounding system. NEC 250 requires grounding electrode system for all services.",
  },
];

// ─── Quantity Sanity Checks ──────────────────────────────────────────────────

interface QuantityRule {
  category: string | RegExp;
  unit: string;
  /** Max reasonable quantity PER PROJECT of this type */
  maxPerProject: number;
  /** Multiplier of project SF that's the max (for area-based items) */
  maxMultiplierOfProjectSF?: number;
  message: string;
}

const QUANTITY_SANITY_RULES: QuantityRule[] = [
  {
    category: /drywall|gypsum/i,
    unit: "SF",
    maxPerProject: 50000,
    maxMultiplierOfProjectSF: 4,
    message: "Drywall quantity seems disproportionate for the project size. Typical residential drywall coverage is 1.5–2.5× floor area (walls + ceilings).",
  },
  {
    category: /flooring/i,
    unit: "SF",
    maxMultiplierOfProjectSF: 1.15,
    maxPerProject: 30000,
    message: "Flooring quantity exceeds the project floor area. Flooring SF should be ≤110% of floor area (accounting for waste).",
  },
  {
    category: /roofing/i,
    unit: "SF",
    maxMultiplierOfProjectSF: 1.5,
    maxPerProject: 20000,
    message: "Roofing quantity seems high relative to project floor area. Typical pitch factor adds 10–40% over floor area.",
  },
];

// ─── Core Validator ──────────────────────────────────────────────────────────

export interface ValidationContext {
  projectDomain: "residential" | "commercial" | "civil" | "industrial" | undefined;
  projectName: string;
  projectDescription?: string;
  totalFloorAreaSF?: number;
  specs?: string[];
  allLineItems: LineItem[];
}

/**
 * Determine if the project context suggests proximity to water features.
 */
function isWaterAdjacentProject(ctx: ValidationContext): boolean {
  const searchText = [
    ctx.projectName,
    ctx.projectDescription ?? "",
    ...(ctx.specs ?? []),
  ].join(" ").toLowerCase();

  return WATER_CONTEXT_SIGNALS.some((p) => p.test(searchText));
}

/**
 * Validate a single line item against full project context.
 */
export function validateLineItem(
  item: LineItem,
  ctx: ValidationContext,
): ValidatedLineItem {
  const issues: ValidationIssue[] = [];
  const desc = `${item.description} ${item.category}`.toLowerCase();

  // ── 1. Domain Compatibility ────────────────────────────────────────────
  if (ctx.projectDomain === "civil") {
    for (const rule of CIVIL_INCOMPATIBLE_MATERIALS) {
      if (rule.pattern.test(desc)) {
        issues.push({
          code: "DOMAIN_INCOMPATIBLE",
          severity: "error",
          message: `"${rule.label}" is an interior/residential material and should not appear in a civil site development estimate.`,
          suggestion: `Remove this item — it was likely extracted in error from a residential context. Civil/site projects do not include ${rule.label.toLowerCase()}.`,
          engineeringNote: `A licensed civil engineer would never specify ${rule.label.toLowerCase()} in a site utility or infrastructure bid package.`,
        });
        break;
      }
    }
  }

  if (ctx.projectDomain === "residential") {
    for (const rule of RESIDENTIAL_INCOMPATIBLE_MATERIALS) {
      if (rule.pattern.test(desc)) {
        issues.push({
          code: "DOMAIN_INCOMPATIBLE",
          severity: "warning",
          message: `"${rule.label}" is a civil infrastructure item and is unusual in a residential scope.`,
          suggestion: `Verify this item belongs in the residential estimate. If the project includes site utilities, they may need a separate civil bid package.`,
          engineeringNote: `${rule.label} is typically bid separately as a civil subcontract, not included in a residential GC estimate.`,
        });
        break;
      }
    }
  }

  // ── 2. Environmental Context (Water Proximity) ─────────────────────────
  const isWaterAdjacent = isWaterAdjacentProject(ctx);
  if (isWaterAdjacent) {
    for (const rule of WATER_INCOMPATIBLE_MATERIALS) {
      if (rule.pattern.test(desc)) {
        issues.push({
          code: "WATER_INCOMPATIBLE",
          severity: "error",
          message: `"${rule.label}" was found in a project with water features (pond, detention basin, or drainage). ${rule.reason}`,
          suggestion: rule.suggestion,
          engineeringNote: rule.reason,
        });
        break;
      }
    }
  }

  // ── 3. General Outdoor/Exterior Check ─────────────────────────────────
  // Drywall in any exterior or below-grade context is wrong
  const isOutdoorScope = /\boutdoor\b|\bexterior\b|\bsite\b|\bbelow.grade\b|\bunderground\b/i.test(
    [ctx.projectName, ctx.projectDescription ?? ""].join(" ")
  );
  if (isOutdoorScope && /\bdrywall\b|\bgypsum\b/i.test(desc)) {
    if (!issues.some((i) => i.code === "WATER_INCOMPATIBLE")) {
      issues.push({
        code: "OUTDOOR_INCOMPATIBLE",
        severity: "error",
        message: `Drywall/gypsum specified in an outdoor or below-grade scope. Gypsum products are not rated for exterior or moisture-exposed applications.`,
        suggestion: `Replace with cement board, fiber cement panel, or exterior-rated sheathing. Drywall outdoors will fail within weeks.`,
        engineeringNote: `IRC R702 and IBC require moisture-resistant materials in wet locations. Gypsum board (even MR type) is not approved for exterior applications.`,
      });
    }
  }

  // ── 4. Dependency Checks ───────────────────────────────────────────────
  for (const rule of DEPENDENCY_RULES) {
    if (rule.triggerPattern.test(desc)) {
      const dependencyPresent = ctx.allLineItems.some((other) =>
        other.id !== item.id && rule.requiredPattern.test(`${other.description} ${other.category}`)
      );
      if (!dependencyPresent) {
        issues.push({
          code: `MISSING_DEPENDENCY_${rule.requiredLabel.toUpperCase().replace(/\s+/g, "_")}`,
          severity: rule.severity,
          message: rule.message,
          suggestion: `Add "${rule.requiredLabel}" line items to complete this scope. Omitting connected components creates scope gaps that will surface as change orders in the field.`,
          engineeringNote: rule.message,
        });
      }
    }
  }

  // ── 5. Quantity Sanity ─────────────────────────────────────────────────
  const projectSF = ctx.totalFloorAreaSF ?? 0;
  for (const rule of QUANTITY_SANITY_RULES) {
    const catMatch = typeof rule.category === "string"
      ? item.category.toLowerCase() === rule.category.toLowerCase()
      : rule.category.test(item.category);

    if (catMatch && item.unit.toUpperCase() === rule.unit) {
      const maxQty = Math.max(
        rule.maxPerProject,
        rule.maxMultiplierOfProjectSF && projectSF > 0
          ? projectSF * rule.maxMultiplierOfProjectSF
          : 0
      );

      if (item.quantity > maxQty && maxQty > 0) {
        issues.push({
          code: "QUANTITY_ANOMALY",
          severity: "warning",
          message: `${item.category} quantity (${item.quantity.toLocaleString()} ${rule.unit}) exceeds what's reasonable for this project size (max ~${maxQty.toLocaleString()} ${rule.unit}). ${rule.message}`,
          suggestion: `Verify quantity against plan takeoff. AI may have multiplied by number of units/lots rather than extracting a per-building quantity.`,
        });
      }
    }
  }

  // ── 6. Zero-Cost Critical Items ────────────────────────────────────────
  const isCriticalCategory = /sewer|storm|water|paving|framing|foundation|concrete|earthwork/i.test(item.category);
  if (isCriticalCategory && item.unitCost === 0 && item.quantity > 0) {
    issues.push({
      code: "ZERO_UNIT_COST",
      severity: "warning",
      message: `${item.category} line item has a quantity of ${item.quantity} ${item.unit} but $0 unit cost. This is a critical scope item that should have a real cost.`,
      suggestion: `Manually set the unit cost. ${item.category} at $0 will understate the bid and create a field cost overrun.`,
    });
  }

  // ── 7. Disproportionate Cost ───────────────────────────────────────────
  const totalEstimateCost = ctx.allLineItems.reduce((s, i) => s + i.totalCost, 0);
  if (totalEstimateCost > 0 && item.totalCost > totalEstimateCost * 0.5 && item.totalCost > 100000) {
    issues.push({
      code: "COST_DOMINANCE",
      severity: "warning",
      message: `This single line item represents ${Math.round((item.totalCost / totalEstimateCost) * 100)}% of the total estimate cost ($${item.totalCost.toLocaleString()}). Single items rarely dominate a well-itemized estimate.`,
      suggestion: `Break this item into sub-components or verify the quantity and unit cost are correct. Dominant single items are a sign of aggregation error in AI extraction.`,
    });
  }

  // ── Determine overall status ───────────────────────────────────────────
  let validationStatus: ValidatedLineItem["validationStatus"] = "pass";
  if (issues.some((i) => i.severity === "error")) validationStatus = "error";
  else if (issues.some((i) => i.severity === "warning")) validationStatus = "warning";

  // Merge into existing needsReview flag
  const merged: ValidatedLineItem = {
    ...item,
    validationIssues: issues.length > 0 ? issues : undefined,
    validationStatus: issues.length > 0 ? validationStatus : "pass",
  };

  if (validationStatus === "error") {
    merged.needsReview = true;
    merged.reviewReason = issues
      .filter((i) => i.severity === "error")
      .map((i) => i.message)
      .join(" | ");
    // Reduce confidence for error-flagged items
    merged.confidence = Math.min(merged.confidence, 0.3);
  } else if (validationStatus === "warning" && !merged.needsReview) {
    merged.needsReview = true;
    merged.reviewReason = issues
      .filter((i) => i.severity === "warning")
      .map((i) => i.message)
      .join(" | ");
    merged.confidence = Math.min(merged.confidence, 0.65);
  }

  return merged;
}

/**
 * Validate all line items in an estimate with full context.
 * Call this after estimate generation, before persisting.
 */
export function validateEstimate(
  lineItems: LineItem[],
  extraction: Pick<ExtractionResult, "project_domain" | "overall_dimensions" | "specs">,
  projectName: string,
): ValidatedLineItem[] {
  const totalFloorAreaSF = lineItems
    .filter((i) => /flooring|floor\s*area/i.test(i.category) && i.unit.toUpperCase() === "SF")
    .reduce((s, i) => s + i.totalCost, 0) > 0
    ? lineItems
        .filter((i) => /flooring/i.test(i.category) && i.unit.toUpperCase() === "SF")
        .reduce((s, i) => s + i.quantity, 0)
    : 0;

  const ctx: ValidationContext = {
    projectDomain: extraction.project_domain,
    projectName,
    projectDescription: extraction.overall_dimensions,
    specs: extraction.specs,
    totalFloorAreaSF,
    allLineItems: lineItems,
  };

  const validated = lineItems.map((item) => validateLineItem(item, ctx));

  // Summary log
  const errorCount = validated.filter((i) => i.validationStatus === "error").length;
  const warnCount = validated.filter((i) => i.validationStatus === "warning").length;

  if (errorCount > 0 || warnCount > 0) {
    console.log(
      `[Validator] ${projectName}: ${errorCount} errors, ${warnCount} warnings out of ${lineItems.length} items`
    );
    validated
      .filter((i) => i.validationStatus === "error")
      .slice(0, 5)
      .forEach((i) => console.log(`  ❌ [${i.category}] ${i.description.slice(0, 60)} — ${i.validationIssues?.[0]?.code}`));
  }

  return validated;
}

/**
 * Get a summary of all validation issues across an estimate.
 */
export function getValidationSummary(items: ValidatedLineItem[]) {
  const errors = items.filter((i) => i.validationStatus === "error");
  const warnings = items.filter((i) => i.validationStatus === "warning");
  const passed = items.filter((i) => !i.validationStatus || i.validationStatus === "pass");

  const issueCodes = items
    .flatMap((i) => i.validationIssues ?? [])
    .reduce((acc, issue) => {
      acc[issue.code] = (acc[issue.code] ?? 0) + 1;
      return acc;
    }, {} as Record<string, number>);

  return {
    total: items.length,
    errorCount: errors.length,
    warningCount: warnings.length,
    passCount: passed.length,
    issueCodes,
    topIssues: Object.entries(issueCodes)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5),
    estimateIsClean: errors.length === 0 && warnings.length === 0,
  };
}
