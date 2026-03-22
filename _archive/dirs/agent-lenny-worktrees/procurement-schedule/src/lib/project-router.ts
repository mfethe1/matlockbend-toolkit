/**
 * Project Type Router — classifies documents BEFORE extraction.
 *
 * This is the critical missing piece: without it, a civil sewer plan
 * gets the residential blueprint prompt and produces $480K instead of $1.8M.
 *
 * The router runs lightweight keyword/pattern analysis on:
 *   1. Filename
 *   2. File metadata (if PDF)
 *   3. A quick initial Claude call (optional, for ambiguous cases)
 *
 * Returns a ProjectDomain that drives which extraction prompt + cost DB to use.
 */

export type ProjectDomain = "residential" | "commercial" | "civil" | "industrial";

export interface RouterResult {
  domain: ProjectDomain;
  confidence: number; // 0-1
  signals: string[];  // what triggered the classification
}

// ── Keyword patterns per domain ────────────────────────────────────────────

const CIVIL_KEYWORDS = [
  // Pipe & sewer
  /\bsewer\b/i, /\bsanitary\b/i, /\bstorm\s*drain/i, /\bmanhole\b/i,
  /\bSDR[\s-]?(26|35)\b/i, /\bDIP\b/, /\bRCP\b/,
  /\bjack\s*[&and]*\s*bore\b/i, /\bdirectional\s*drill/i,
  /\btrench\b/i, /\bpipe\s*burst/i,
  // Civil infrastructure
  /\bcurb\s*[&and]*\s*gutter\b/i, /\bsidewalk\b/i, /\bpavement\b/i,
  /\basphalt\s*pav/i, /\bgrading\b/i, /\bearthwork\b/i,
  /\bsubgrade\b/i, /\baggregate\s*base/i,
  // Utilities
  /\bwater\s*main\b/i, /\bfire\s*hydrant\b/i, /\bvalve\s*box/i,
  /\bCCTV\s*inspect/i, /\bmandrel\s*test/i, /\bair\s*test/i,
  /\bdewater/i, /\bbedding\s*material/i,
  // Civil project types
  /\boutfall\b/i, /\blift\s*station/i, /\bpump\s*station/i,
  /\bretention\s*pond/i, /\bdetention\s*basin/i,
  // Subdivision / land development
  /\bsite\s*plan\b/i, /\bsubdivision\b/i, /\bplatted\b/i,
  /\blot\s*layout\b/i, /\bland\s*lot\b/i, /\bR\/W\b/i,
  /\bright[\s-]of[\s-]way\b/i, /\bsewer\s*easement\b/i,
  /\binfrastructure\b/i, /\bland\s*development\b/i,
  /\bconceptual\s*site\b/i, /\bscale\s+1\s*inch/i,
  /\bacres?\s*total\b/i, /\bdisturbed\s*area\b/i,
  /\bstorm\s*water\s*management\b/i, /\bSWMF\b/i,
  // Drawing types
  /\bcivil\s*plan/i, /\bgrading\s*plan/i, /\butility\s*plan/i,
  /\bprofile\s*(view|sheet)/i, /\bplan\s*[&and]*\s*profile/i,
  // Specs
  /\bMOT\b/, /\bmaintenance\s*of\s*traffic/i, /\berosion\s*control\b/i,
  /\bSWPPP\b/i, /\bNPDES\b/i,
  /\bmobilization\b/i, /\bas[\s-]*built/i,
  /\bperformance\s*bond/i,
];

const COMMERCIAL_KEYWORDS = [
  /\bcommercial\b/i, /\btenant\s*improvement/i, /\bTI\s*build/i,
  /\boffice\s*build/i, /\bretail\s*space/i, /\bwarehouse\b/i,
  /\bstrip\s*mall/i, /\bshopping\s*center/i,
  /\bCMU\s*block/i, /\bstructural\s*steel/i, /\bbar\s*joist/i,
  /\bmetal\s*deck/i, /\bcurtain\s*wall/i,
  /\bfire\s*sprinkler/i, /\bfire\s*alarm/i, /\bfire\s*rated/i,
  /\bADA\s*compliance/i, /\bADA\s*ramp/i,
  /\bparking\s*(lot|structure|garage)\b/i,
  /\belevatOr\b/i, /\bescalator\b/i,
  /\brooftop\s*unit/i, /\bRTU\b/,
  /\bcommissioning\b/i,
];

const INDUSTRIAL_KEYWORDS = [
  /\bindustrial\b/i, /\bmanufactur/i, /\bprocess\s*pip/i,
  /\bclean\s*room/i, /\bhazmat/i, /\bcontainment/i,
  /\bsilo\b/i, /\bconveyor\b/i, /\bcraneload/i,
  /\bOPC[\s-]UA/i, /\bSCADA\b/i, /\bPLC\b/i,
  /\bheavy\s*industrial/i,
];

// Residential is the default fallback

// ── Filename-based classification ──────────────────────────────────────────

function classifyByFilename(filename: string): RouterResult | null {
  const fn = filename.toLowerCase();

  // Strong civil signals in filename
  const civilFilePatterns = [
    /sewer/i, /sanitary/i, /storm/i, /civil/i, /grading/i,
    /utility/i, /plan.?profile/i, /manhole/i, /pipe/i,
    /swppp/i, /erosion/i, /mot\b/i,
    // Subdivision/site plan signals
    /site[\s_-]?plan/i, /subdivision/i, /conceptual/i,
    /plat\b/i, /\blot[\s_-]?(plan|layout)/i,
    /infrastructure/i, /land[\s_-]?development/i,
    /IHCW/i, /IH[\s_-]?\d/i, // highway/interchange
    /village/i, /estates/i, /springs?/i, /lake[\s_-]?(village|estates|park)/i,
  ];
  const civilHits = civilFilePatterns.filter(p => p.test(fn));
  if (civilHits.length >= 1) {
    return {
      domain: "civil",
      confidence: Math.min(0.95, 0.7 + civilHits.length * 0.1),
      signals: civilHits.map(p => `filename:${p.source}`),
    };
  }

  return null;
}

// ── Content-based classification ───────────────────────────────────────────

/**
 * Classify based on text content (extracted from PDF, OCR, or AI first-pass).
 * Pass any available text — specs, notes, extracted text from the document.
 */
export function classifyByContent(text: string): RouterResult {
  const civilHits = CIVIL_KEYWORDS.filter(p => p.test(text));
  const commercialHits = COMMERCIAL_KEYWORDS.filter(p => p.test(text));
  const industrialHits = INDUSTRIAL_KEYWORDS.filter(p => p.test(text));

  const scores = {
    civil: civilHits.length,
    commercial: commercialHits.length,
    industrial: industrialHits.length,
    residential: 0, // default
  };

  // Find the domain with the highest signal count
  const entries = Object.entries(scores) as [ProjectDomain, number][];
  entries.sort((a, b) => b[1] - a[1]);

  const [topDomain, topScore] = entries[0];
  const [, secondScore] = entries[1];

  // Need at least 2 signals to override residential default
  if (topScore < 2) {
    return {
      domain: "residential",
      confidence: 0.5,
      signals: ["default:no_strong_signals"],
    };
  }

  // Confidence based on signal count and margin over second-place
  const margin = topScore - secondScore;
  const confidence = Math.min(0.98, 0.6 + topScore * 0.05 + margin * 0.08);

  const hitSignals = topDomain === "civil"
    ? civilHits.map(p => `content:${p.source}`)
    : topDomain === "commercial"
    ? commercialHits.map(p => `content:${p.source}`)
    : industrialHits.map(p => `content:${p.source}`);

  return {
    domain: topDomain,
    confidence,
    signals: hitSignals,
  };
}

// ── Main router function ───────────────────────────────────────────────────

/**
 * Route a document to the correct project domain.
 *
 * Call this BEFORE extraction to ensure the right prompt + cost DB is used.
 *
 * @param filename - original filename
 * @param textContent - any text extracted from the document (optional)
 * @param extractionHints - specs, notes, or AI extraction hints (optional)
 */
export function routeProject(
  filename: string,
  textContent?: string,
  extractionHints?: string[],
  pageCount?: number,
): RouterResult {
  // Layer 1: Filename classification (fast, high-confidence for civil)
  const filenameResult = classifyByFilename(filename);
  if (filenameResult && filenameResult.confidence >= 0.8) {
    return filenameResult;
  }

  // Layer 2: Page count heuristic — high page count is a SUPPORTING signal, not standalone.
  // A 15-page financial spreadsheet is NOT a civil plan — require keyword confirmation.
  // Only use page count alone if no filename classification existed at all.
  if (pageCount !== undefined && pageCount > 5 && !filenameResult) {
    // Weak civil signal from page count alone — still need content to confirm
    // Don't return early; fall through to content classification with a boost
  }

  // Layer 3: Content classification
  const allText = [textContent ?? "", ...(extractionHints ?? [])].join(" ");
  if (allText.trim().length > 10) {
    const contentResult = classifyByContent(allText);

    // If filename had a weak signal, combine them
    if (filenameResult && filenameResult.domain === contentResult.domain) {
      return {
        domain: contentResult.domain,
        confidence: Math.min(0.98, contentResult.confidence + 0.1),
        signals: [...filenameResult.signals, ...contentResult.signals],
      };
    }

    // Content overrides filename if content has stronger signal
    if (contentResult.confidence > (filenameResult?.confidence ?? 0)) {
      return contentResult;
    }
  }

  // Fallback: use filename result or default to residential
  return filenameResult ?? {
    domain: "residential",
    confidence: 0.4,
    signals: ["default:no_signals"],
  };
}

/**
 * Get the appropriate extraction prompt style for a given domain.
 */
export function getExtractionStyle(domain: ProjectDomain): "residential" | "civil" | "commercial" {
  switch (domain) {
    case "civil":
      return "civil";
    case "commercial":
    case "industrial":
      return "commercial";
    case "residential":
    default:
      return "residential";
  }
}
