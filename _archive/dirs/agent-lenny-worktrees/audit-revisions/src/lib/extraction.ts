/**
 * Blueprint Extraction via Claude Vision API
 */

import { exec } from "node:child_process";
import { promisify } from "node:util";
import { randomUUID } from "node:crypto";
import { mkdtemp, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { tmpdir } from "node:os";

const execAsync = promisify(exec);
const PDF_RENDER_DPI = 150;
const PDF_RENDER_MAX_PAGES = 10;

export interface ExtractedRoom {
  name: string;
  area_sf: number;
  perimeter_lf: number;
  doors: number;
  windows: number;
  room_type: string; // "kitchen", "bathroom", "bedroom", "living", "other"
}

/** A structured line item from AI extraction (photo/blueprint with scope detection). */
export interface ExtractedLineItem {
  description: string;
  quantity: number;
  unit: string;
  unit_price_estimate: number;
  confidence?: number; // 0-100
  source_note?: string;
  flags?: string[];
}

/** A lot extracted from a subdivision/site plan. */
export interface ExtractedLot {
  name: string;           // "Lot 1", "Lot 42", etc.
  area_sf: number;        // lot area in sqft
  polygon?: [number, number][]; // polygon vertices (normalized 0-1000)
  lot_type?: "residential" | "commercial" | "open_space" | "utility" | "road_row";
  notes?: string;
}

export interface ExtractionResult {
  rooms: ExtractedRoom[];
  materials_noted: string[];
  overall_dimensions: string;
  specs: string[];
  /** Structured line items from AI extraction (photo/civil scopes). */
  line_items?: ExtractedLineItem[];
  /** Lots extracted from subdivision/site plans. */
  lots?: ExtractedLot[];
  /** Total lot count mentioned in the plans (even if not all individually extracted). */
  total_lot_count?: number;
  /** Hint for the project name from the extraction AI. */
  project_name_hint?: string;
  /** The type/domain of construction detected */
  project_domain?: "residential" | "commercial" | "civil" | "industrial";
  /** Document classification hint from extraction */
  document_type?: string;
  /** Warnings/flags found during extraction (spec conflicts, NIC items, etc.) */
  warnings?: string[];
}

export type DocumentClass = "blueprint" | "site_photo" | "spec_sheet" | "material_photo" | "unknown";

const BLUEPRINT_KEYWORDS = /blueprint|plan|sheet|drawing|floor/i;

export function classifyDocument(mimeType: string, filename: string): DocumentClass {
  if (mimeType === "application/pdf") return "blueprint";
  if (mimeType.startsWith("image/")) {
    if (BLUEPRINT_KEYWORDS.test(filename)) return "blueprint";
    return "site_photo";
  }
  return "unknown";
}

/** Check once whether pdftoppm is on PATH */
let _pdftoppmAvailable: boolean | null = null;
async function isPdftoppmAvailable(): Promise<boolean> {
  if (_pdftoppmAvailable !== null) return _pdftoppmAvailable;
  try {
    await execAsync("pdftoppm -v", { timeout: 5000 });
    _pdftoppmAvailable = true;
  } catch {
    _pdftoppmAvailable = false;
  }
  return _pdftoppmAvailable;
}

async function splitPdfToImageBase64Pages(base64Pdf: string, filename: string, maxPages = PDF_RENDER_MAX_PAGES): Promise<string[]> {
  // Prefer pdftoppm (rasterizes to JPEG) when available
  if (await isPdftoppmAvailable()) {
    const tmpDir = await mkdtemp(join(tmpdir(), `bb-pdf-${randomUUID()}-`));
    const pdfPath = join(tmpDir, `${randomUUID()}.pdf`);
    const outputPrefix = join(tmpDir, "page");
    const images: string[] = [];
    try {
      await writeFile(pdfPath, Buffer.from(base64Pdf, "base64"));
      const cmd = `pdftoppm -f 1 -l ${maxPages} -r ${PDF_RENDER_DPI} -jpeg "${pdfPath}" "${outputPrefix}"`;
      await execAsync(cmd, { timeout: 180000, maxBuffer: 20 * 1024 * 1024 });
      const files = (await readdir(tmpDir))
        .filter((name) => name.startsWith("page-") && name.endsWith(".jpg"))
        .sort();
      for (const fileName of files) {
        const raw = await readFile(join(tmpDir, fileName));
        images.push(raw.toString("base64"));
      }
      if (images.length > 0) return images;
    } catch (err) {
      console.warn(`[PDF] pdftoppm failed (${err instanceof Error ? err.message : err}), falling back to native PDF mode`);
    } finally {
      try { await rm(tmpDir, { recursive: true, force: true }); } catch { /* best effort */ }
    }
  }

  // Native PDF mode: use pdf-lib to split into Claude-sized chunks (pure JS, no native deps).
  // Each chunk is returned with a sentinel so callers use `document` content blocks.
  console.log(`[PDF] pdftoppm unavailable — using pdf-lib chunking for ${filename}`);
  try {
    const { splitPdfIntoChunks, needsChunking } = await import("./pdf-splitter");
    const pdfBytes = Buffer.from(base64Pdf, "base64");
    const chunks = needsChunking(pdfBytes)
      ? await splitPdfIntoChunks(pdfBytes)
      : [{ base64: base64Pdf, mimeType: "application/pdf" as const, pageRange: "all", sizeBytes: pdfBytes.length }];
    // Respect maxPages limit (each chunk = ~3 pages, so maxPages/3 chunks ≈ maxPages)
    const limited = chunks.slice(0, Math.ceil(maxPages / 3));
    console.log(`[PDF] Split into ${chunks.length} chunks, using first ${limited.length}`);
    return limited.map((chunk) => `__PDF_NATIVE__:${chunk.base64}`);
  } catch (splitErr) {
    console.error(`[PDF] pdf-lib split failed:`, splitErr);
    // Last resort: single native block (may fail for very large PDFs)
    return [`__PDF_NATIVE__:${base64Pdf}`];
  }
}

export async function renderPdfToImageBase64s(base64Pdf: string, filename: string, maxPages = PDF_RENDER_MAX_PAGES): Promise<string[]> {
  return splitPdfToImageBase64Pages(base64Pdf, filename, maxPages);
}

const PDF_NATIVE_PREFIX = "__PDF_NATIVE__:";

/** Build the Claude API content block for an image frame or native PDF. */
export function buildImageContentBlock(
  frame: string,
  fallbackMimeType = "image/jpeg",
): Record<string, unknown> {
  if (frame.startsWith(PDF_NATIVE_PREFIX)) {
    const pdfBase64 = frame.slice(PDF_NATIVE_PREFIX.length);
    return {
      type: "document",
      source: {
        type: "base64",
        media_type: "application/pdf",
        data: pdfBase64,
      },
    };
  }
  return {
    type: "image",
    source: {
      type: "base64",
      media_type: fallbackMimeType,
      data: frame,
    },
  };
}

/** True if a frame array represents a native PDF (single-element with sentinel). */
export function isNativePdfFrames(frames: string[]): boolean {
  return frames.length === 1 && frames[0].startsWith(PDF_NATIVE_PREFIX);
}

export async function extractFromDocument(
  base64: string,
  mimeType: string,
  filename: string
): Promise<ExtractionResult> {
  const docClass = classifyDocument(mimeType, filename);

  if (docClass === "site_photo") {
    const photoResult = await extractFromPhoto(base64, mimeType, filename);
    return photoToExtractionResult(photoResult);
  }

  // ── Project Domain Router (pre-extraction) ──────────────────────────────
  // Check if this is a civil/utility project BEFORE running the extraction
  // prompt. This is the fix for the $480K→$1.8M discrepancy: civil plans
  // need a completely different extraction approach than residential blueprints.
  const { routeProject, getExtractionStyle } = await import("./project-router");

  // For PDFs, get page count to inform routing (>5 pages → almost certainly civil/site plan)
  let pageCount: number | undefined;
  if (mimeType === "application/pdf") {
    try {
      const { getPdfPageCount } = await import("./pdf-splitter");
      pageCount = await getPdfPageCount(Buffer.from(base64, "base64"));
    } catch { /* ignore — routing still works without it */ }
  }

  const routerResult = routeProject(filename, undefined, undefined, pageCount);

  console.log(
    `[Extraction] Router: domain=${routerResult.domain} confidence=${routerResult.confidence} ` +
    `signals=[${routerResult.signals.join(", ")}]`
  );

  if (getExtractionStyle(routerResult.domain) === "civil") {
    const { extractCivilProject } = await import("./civil-extraction");
    const civilResult = await extractCivilProject(base64, mimeType, filename);
    
    // Fallback: if civil extraction got nothing useful, retry with general extraction.
    // This handles non-blueprint PDFs (cost tables, spec books) that page-count-routed to civil.
    const hasUsefulOutput = (civilResult.line_items?.length ?? 0) > 0 ||
      (civilResult.lots?.length ?? 0) > 0 ||
      (civilResult.rooms?.length ?? 0) > 0;
    
    if (!hasUsefulOutput) {
      console.log(`[Extraction] Civil returned empty — falling back to general extraction for ${filename}`);
      const generalResult = await extractFromBlueprint(base64, mimeType);
      generalResult.project_domain = generalResult.project_domain || "commercial";
      return generalResult;
    }
    
    return civilResult;
  }

  // PDFs, blueprint images, and everything else use the existing extractor
  const result = await extractFromBlueprint(base64, mimeType);
  // Tag with the router's domain detection
  result.project_domain = routerResult.domain;
  return result;
}

export function mergeExtractionResults(results: ExtractionResult[]): ExtractionResult {
  if (results.length === 0) {
    return {
      rooms: [],
      materials_noted: [],
      overall_dimensions: '',
      specs: [],
    }
  }

  const rooms = results.flatMap((r, index) =>
    r.rooms.map((room) => ({
      ...room,
      name: `${room.name} (Doc ${index + 1})`,
    }))
  )

  const materials = Array.from(new Set(results.flatMap((r) => r.materials_noted)))
  const specs = Array.from(new Set(results.flatMap((r) => r.specs)))
  const dimensions = results
    .map((r, i) => r.overall_dimensions ? `Doc ${i + 1}: ${r.overall_dimensions}` : '')
    .filter(Boolean)
    .join(' | ')

  // Merge lots — deduplicate by name
  const allLots = results.flatMap((r) => r.lots ?? []);
  const lotMap = new Map<string, typeof allLots[0]>();
  for (const lot of allLots) {
    const key = lot.name.toLowerCase().replace(/\s+/g, "");
    if (!lotMap.has(key) || (lot.polygon && !lotMap.get(key)?.polygon)) {
      lotMap.set(key, lot);
    }
  }
  const lots = Array.from(lotMap.values());

  // Take the highest total_lot_count from any result
  const total_lot_count = Math.max(...results.map(r => r.total_lot_count ?? 0), lots.length);

  // Merge project_name_hint — pick the first non-empty hint, prefer shorter/cleaner names
  const projectNameHints = results
    .map((r) => r.project_name_hint)
    .filter((h): h is string => !!h && h.length > 0);
  const project_name_hint = projectNameHints.length > 0
    ? projectNameHints.sort((a, b) => a.length - b.length)[0] // shortest = most likely a real name
    : undefined;

  // Merge project_domain — pick the first non-empty domain
  const project_domain = results.find((r) => r.project_domain)?.project_domain;

  // Merge line_items from all results
  const line_items = results.flatMap((r) => r.line_items ?? []);

  return {
    rooms,
    materials_noted: materials,
    overall_dimensions: dimensions || 'Multi-document project',
    specs,
    lots: lots.length > 0 ? lots : undefined,
    total_lot_count: total_lot_count > 0 ? total_lot_count : undefined,
    project_name_hint,
    project_domain,
    line_items: line_items.length > 0 ? line_items : undefined,
  }
}

const MOCK_EXTRACTION: ExtractionResult = {
  rooms: [
    {
      name: "Master Bedroom",
      area_sf: 320,
      perimeter_lf: 72,
      doors: 1,
      windows: 2,
      room_type: "bedroom",
    },
    {
      name: "Bedroom 2",
      area_sf: 180,
      perimeter_lf: 54,
      doors: 1,
      windows: 1,
      room_type: "bedroom",
    },
    {
      name: "Bedroom 3",
      area_sf: 165,
      perimeter_lf: 52,
      doors: 1,
      windows: 1,
      room_type: "bedroom",
    },
    {
      name: "Living Room",
      area_sf: 420,
      perimeter_lf: 82,
      doors: 2,
      windows: 3,
      room_type: "living",
    },
    {
      name: "Kitchen",
      area_sf: 250,
      perimeter_lf: 64,
      doors: 1,
      windows: 1,
      room_type: "kitchen",
    },
    {
      name: "Dining Room",
      area_sf: 180,
      perimeter_lf: 54,
      doors: 1,
      windows: 1,
      room_type: "other",
    },
    {
      name: "Master Bathroom",
      area_sf: 120,
      perimeter_lf: 44,
      doors: 1,
      windows: 1,
      room_type: "bathroom",
    },
    {
      name: "Bathroom 2",
      area_sf: 65,
      perimeter_lf: 32,
      doors: 1,
      windows: 1,
      room_type: "bathroom",
    },
    {
      name: "Laundry Room",
      area_sf: 45,
      perimeter_lf: 27,
      doors: 1,
      windows: 0,
      room_type: "other",
    },
    {
      name: "Garage",
      area_sf: 480,
      perimeter_lf: 88,
      doors: 2,
      windows: 0,
      room_type: "other",
    },
  ],
  materials_noted: [
    "Hardwood flooring indicated in living areas",
    "Tile in bathrooms and kitchen",
    "Standard drywall finish throughout",
    "Asphalt shingle roof",
    "Vinyl siding exterior",
  ],
  overall_dimensions: "60' × 40' single-story ranch",
  specs: [
    "8' ceiling height throughout",
    "Standard 2×4 framing",
    "R-13 wall insulation",
    "R-38 attic insulation",
    "200A electrical service",
  ],
  project_domain: "residential",
};

/**
 * Extract construction data from a blueprint image using Claude Vision API.
 */
export async function extractFromBlueprint(
  imageBase64: string,
  mimeType: string
): Promise<ExtractionResult> {
  const apiKey = process.env.ANTHROPIC_API_KEY;
  const allowMock = process.env.ALLOW_MOCK_EXTRACTION === "1";

  if (!apiKey) {
    if (allowMock) {
      console.log('[Extraction] No API key found, ALLOW_MOCK_EXTRACTION=1 so using mock data');
      return MOCK_EXTRACTION;
    }
    throw new Error('ANTHROPIC_API_KEY not configured. Refusing mock fallback in production mode.');
  }

  const imageFrames = mimeType === 'application/pdf'
    ? await renderPdfToImageBase64s(imageBase64, 'document.pdf')
    : [imageBase64];

  if (!imageFrames.length) {
    throw new Error('[Extraction] No image content available for analysis');
  }

  const prompt = `You are a construction estimator analyzing a residential floor plan or blueprint.

Extract the following information and return ONLY valid JSON (no markdown, no explanation):

{
  "rooms": [
    {
      "name": "Room Name",
      "area_sf": <number>,
      "perimeter_lf": <number>,
      "doors": <count>,
      "windows": <count>,
      "room_type": "kitchen" | "bathroom" | "bedroom" | "living" | "other"
    }
  ],
  "materials_noted": ["material 1", "material 2"],
  "overall_dimensions": "dimensions as string",
  "specs": ["spec 1", "spec 2"],
  "project_domain": "residential" | "commercial" | "civil" | "industrial"
}

Guidelines:
- Measure each room's area in square feet
- Calculate perimeter in linear feet
- Count doors and windows per room
- Classify room_type appropriately
- Note any materials, finishes, or specs visible on the plan
- If dimensions are not labeled, estimate based on typical residential construction
- Assume 8' ceiling height unless noted otherwise`;

  const merged: ExtractionResult = {
    rooms: [],
    materials_noted: [],
    overall_dimensions: "Multi-page blueprint",
    specs: [],
    project_domain: "residential",
  };

  const materialSet = new Set<string>();
  const specSet = new Set<string>();
  const dimParts: string[] = [];

  const chunkPromises = imageFrames.map(async (data, i) => {
    try {
      const response = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-api-key": apiKey,
          "anthropic-version": "2023-06-01",
        },
        body: JSON.stringify({
          model: "claude-sonnet-4-6",
          max_tokens: 4096,
          messages: [
            {
              role: "user",
              content: [
                buildImageContentBlock(data),
                {
                  type: "text",
                  text: prompt,
                },
              ],
            },
          ],
        }),
      });

      if (!response.ok) {
        const bodyText = await response.text();
        throw new Error(`[Extraction] API error: ${response.status} ${response.statusText} :: ${bodyText}`);
      }

      const dataRes = await response.json();
      const text = dataRes.content?.[0]?.text;
      if (!text) {
        throw new Error('[Extraction] No text in response');
      }

      const result = parseAIJson<ExtractionResult>(text);
      if (!result) {
        throw new Error("[Extraction] Unable to parse model JSON");
      }

      return { i, result };
    } catch (error) {
      console.error(`[Extraction] Page ${i + 1} error:`, error);
      if (imageFrames.length === 1) {
        throw error;
      }
      return { i, result: null };
    }
  });

  const chunkResults = await Promise.all(chunkPromises);

  for (const { i, result } of chunkResults) {
    if (!result) continue;

    try {
      if (Array.isArray(result.rooms)) {
        merged.rooms.push(...result.rooms);
      }
      result.materials_noted?.forEach((m) => {
        if (!materialSet.has(m)) {
          materialSet.add(m);
          merged.materials_noted.push(m);
        }
      });
      result.specs?.forEach((s) => {
        if (!specSet.has(s)) {
          specSet.add(s);
          merged.specs.push(s);
        }
      });
      if (result.overall_dimensions) {
        dimParts.push(`page-${i + 1}: ${result.overall_dimensions}`);
      }
      if (result.project_domain) {
        merged.project_domain = result.project_domain;
      }

      console.log(`[Extraction] Extracted ${result.rooms?.length || 0} rooms from page ${i + 1}`);
    } catch (error) {
      console.error(`[Extraction] Page ${i + 1} merge error:`, error);
    }
  }

  if (dimParts.length > 0) {
    merged.overall_dimensions = dimParts.join(" | ");
  }

  if (merged.rooms.length === 0 && merged.materials_noted.length === 0 && merged.specs.length === 0) {
    throw new Error('[Extraction] Failed to parse extraction data from blueprint');
  }

  return merged;
}

// ─── Photo Extraction ─────────────────────────────────────────────────────────

/**
 * Photo extraction result — what you get from a site/field photo.
 * Different from blueprint extraction: focuses on visible conditions,
 * materials, defects, and observable scope (not geometric layout).
 */
export interface PhotoExtractionResult {
  /** What kind of photo is this? */
  photo_type: "exterior" | "interior" | "roof" | "site_conditions" | "material_closeup" | "damage" | "mechanical" | "unknown";
  /** Observable areas in SF (approximate — from context clues in photo) */
  estimated_areas: Array<{ scope: string; quantity: number; unit: string; confidence: "high" | "medium" | "low" }>;
  /** Materials visibly present */
  materials_visible: string[];
  /** Existing conditions and defects */
  conditions: string[];
  /** Specific trade scopes observable */
  trade_scopes: string[];
  /** NIC/exclusion notes visible in photo (signs, tags, markings) */
  nic_visible: string[];
  /** Overall site/condition description */
  description: string;
  /** AI confidence in estimates (0-100) */
  confidence_pct: number;
  /** Structured line items with unit prices (commercial/civil scopes) */
  line_items?: Array<{
    description: string;
    quantity: number;
    unit: string;
    unit_price_estimate: number;
    confidence: number;
    source_note?: string;
    flags?: string[];
  }>;
  /** Project name hint inferred from the photo */
  project_name_hint?: string;
  /** The type/domain of construction detected */
  project_domain?: "residential" | "commercial" | "civil" | "industrial";
}

/**
 * Convert PhotoExtractionResult into the standard ExtractionResult format
 * so the estimate engine can process it uniformly.
 */

export function parseAIJson<T>(text: string): T | null {
  if (!text || typeof text !== "string") return null;

  const cleaned = text
    .replace(/```json/g, "")
    .replace(/```/g, "")
    .trim();
  const start = cleaned.indexOf("{");
  if (start < 0) return null;

  let depth = 0;
  let end = -1;
  for (let i = start; i < cleaned.length; i++) {
    const ch = cleaned[i];
    if (ch === "{") depth += 1;
    else if (ch === "}") {
      depth -= 1;
      if (depth === 0) {
        end = i + 1;
        break;
      }
    }
  }

  const candidate = end > 0 ? cleaned.slice(start, end) : cleaned.slice(start);

  try {
    return JSON.parse(candidate) as T;
  } catch {
    const repaired = candidate
      .replace(/,\s*([}\]])/g, "$1")
      .replace(/([\{,]\s*)([A-Za-z0-9_]+)\s*:/g, '$1"$2":');

    try {
      return JSON.parse(repaired) as T;
    } catch {
      return null;
    }
  }
}

export function photoToExtractionResult(photo: PhotoExtractionResult): ExtractionResult {
  // Confidence multipliers — photos often under-estimate visible areas,
  // so we apply a buffer: low=1.25x, medium=1.1x, high=1.0x
  const confidenceMultiplier = (c: "high" | "medium" | "low") =>
    c === "low" ? 1.25 : c === "medium" ? 1.10 : 1.0;

  // Map estimated areas into pseudo-rooms, with confidence-scaled quantities
  const rooms: ExtractedRoom[] = photo.estimated_areas.map(area => ({
    name: area.scope,
    area_sf: area.unit === "SF" ? Math.round(area.quantity * confidenceMultiplier(area.confidence)) : 0,
    perimeter_lf: area.unit === "LF" ? Math.round(area.quantity * confidenceMultiplier(area.confidence)) : 0,
    doors: 0,
    windows: 0,
    room_type: "other" as const,
  }));

  // Also add trade_scopes as pseudo-rooms — these are specific work items
  // the AI identified but didn't put a quantity on. Use avg area from estimated_areas
  // (or a conservative default) so they generate a cost line item.
  const scopeNames = new Set(photo.estimated_areas.map(a => a.scope.toLowerCase().slice(0, 20)));
  const avgSF = photo.estimated_areas.length > 0
    ? photo.estimated_areas.filter(a => a.unit === "SF").reduce((s, a) => s + a.quantity, 0) / Math.max(1, photo.estimated_areas.filter(a => a.unit === "SF").length)
    : 200;

  for (const tradeScope of photo.trade_scopes) {
    // Skip if already covered by estimated_areas
    if (scopeNames.has(tradeScope.toLowerCase().slice(0, 20))) continue;
    // Skip non-actionable scopes (inspection, review, assessment — no cost yet)
    if (/inspect|review|assess|evaluation/i.test(tradeScope)) continue;

    rooms.push({
      name: tradeScope,
      area_sf: Math.round(avgSF * 0.6), // conservative: 60% of avg area
      perimeter_lf: Math.round(Math.sqrt(avgSF * 0.6) * 4),
      doors: 0,
      windows: 0,
      room_type: "other" as const,
    });
  }

  // Combine conditions + trade scopes into specs
  const specs = [
    ...photo.conditions.map(c => `Condition: ${c}`),
    ...photo.trade_scopes.map(t => `Scope: ${t}`),
  ];

  return {
    rooms,
    materials_noted: photo.materials_visible,
    overall_dimensions: photo.description,
    specs,
    line_items: photo.line_items?.map(li => ({
      description: li.description,
      quantity: li.quantity,
      unit: li.unit,
      unit_price_estimate: li.unit_price_estimate,
      confidence: li.confidence,
      source_note: li.source_note,
      flags: li.flags,
    })),
    project_name_hint: photo.project_name_hint,
    project_domain: photo.project_domain,
  };
}

const PHOTO_MOCK: PhotoExtractionResult = {
  photo_type: "exterior",
  estimated_areas: [
    { scope: "Exterior wall siding replacement", quantity: 1200, unit: "SF", confidence: "medium" },
    { scope: "Roof area visible", quantity: 800, unit: "SF", confidence: "low" },
  ],
  materials_visible: ["Vinyl siding — weathered", "Asphalt shingles — granule loss visible", "Wood fascia — paint peeling"],
  conditions: ["Siding: fading and cracking near south face", "Soffit: minor damage at two corners", "Foundation: no visible cracking"],
  trade_scopes: ["Siding replacement or repaint", "Fascia and soffit repair", "Gutter inspection recommended"],
  nic_visible: [],
  description: "Two-story residential exterior — south and west elevations visible",
  confidence_pct: 62,
  line_items: [
    { description: "Vinyl siding removal and replacement", quantity: 1200, unit: "SF", unit_price_estimate: 6.50, confidence: 65, source_note: "Estimated from visible south/west elevations" },
    { description: "Asphalt shingle roof replacement", quantity: 800, unit: "SF", unit_price_estimate: 4.75, confidence: 55, source_note: "Partial roof visible, low confidence on total area" },
    { description: "Fascia board repair/replacement", quantity: 80, unit: "LF", unit_price_estimate: 12.00, confidence: 70, source_note: "Wood fascia with peeling paint visible" },
    { description: "Exterior paint — trim and soffits", quantity: 400, unit: "SF", unit_price_estimate: 3.50, confidence: 60, source_note: "Soffit and trim areas visible" },
  ],
  project_name_hint: "Residential Exterior Renovation",
  project_domain: "residential",
};

/**
 * Supported image MIME types for the Anthropic Vision API
 */
const SUPPORTED_IMAGE_MIME = ["image/jpeg", "image/png", "image/gif", "image/webp"] as const;
type SupportedImageMime = typeof SUPPORTED_IMAGE_MIME[number];

function isSupportedImageMime(mime: string): mime is SupportedImageMime {
  return (SUPPORTED_IMAGE_MIME as readonly string[]).includes(mime);
}

/**
 * Extract construction data from a site/field photo using Claude Vision.
 */
export async function extractFromPhoto(
  imageBase64: string,
  mimeType: string,
  context?: string
): Promise<PhotoExtractionResult> {
  const apiKey = process.env.ANTHROPIC_API_KEY;

  if (!apiKey) {
    console.log("[Photo Extraction] No API key, using mock data");
    return PHOTO_MOCK;
  }

  // Normalize MIME type — browsers sometimes send wrong type
  const normalizedMime = normalizeMimeType(mimeType);
  if (!isSupportedImageMime(normalizedMime)) {
    console.warn(`[Photo Extraction] Unsupported MIME type: ${mimeType}, falling back to mock`);
    return PHOTO_MOCK;
  }

  const contextBlock = context ? `\nFile context: ${context}` : "";

  const prompt = `You are a professional construction estimator analyzing a job site photo or material photo.${contextBlock}
Identify ALL visible construction work, materials, and existing conditions that affect a bid.

Analyze this photo and return ONLY valid JSON (no markdown, no explanation):

{
  "photo_type": "exterior" | "interior" | "roof" | "site_conditions" | "material_closeup" | "damage" | "mechanical" | "unknown",
  "estimated_areas": [
    {
      "scope": "Descriptive scope item visible in photo",
      "quantity": <estimated number>,
      "unit": "SF" | "LF" | "EA" | "SY" | "CY",
      "confidence": "high" | "medium" | "low"
    }
  ],
  "materials_visible": [
    "Specific material with condition (e.g., 'Asphalt shingles - 20+ years, granule loss visible')"
  ],
  "conditions": [
    "Observed condition (e.g., 'South wall: paint peeling, 3-4 inch cracks near window frame')"
  ],
  "trade_scopes": [
    "Inferred scope item (e.g., 'Window caulk replacement', 'Fascia board repair ~40 LF')"
  ],
  "nic_visible": [
    "Any text/signs visible suggesting NIC/exclusions"
  ],
  "description": "Brief overall description of what the photo shows",
  "confidence_pct": <0-100, your overall confidence in these estimates>,
  "line_items": [
    {
      "description": "Specific scope item for bid (e.g., '4\" concrete paving')",
      "quantity": <number — use industry minimums below>,
      "unit": "SF" | "LF" | "EA" | "SY" | "CY",
      "unit_price_estimate": <installed cost per unit in 2025-2026 dollars>,
      "confidence": <0-100>,
      "source_note": "Brief explanation of how you estimated this",
      "flags": ["flag1"]
    }
  ],
  "project_name_hint": "Inferred project name from visible context",
  "project_domain": "residential" | "commercial" | "civil" | "industrial"
}

Guidelines:
- Focus on RESIDENTIAL construction: framing, roofing, siding, windows, doors, drywall, flooring, paint, trim, plumbing fixtures, electrical, HVAC, concrete flatwork, decking, fencing
- Note quantities wherever estimable. Use door height (~7ft), car width (~6ft), brick (4×8"), standard room (~12×12ft) as reference points
- Be specific about what you can actually SEE — don't guess beyond the photo
- For areas: use visual reference points (doors ~7ft, cars ~6ft wide, standard brick ~4x8 inches)
- Mark confidence "low" if dimensions are unclear or partially visible
- List EACH visible defect or condition separately
- If this is clearly a blueprint/drawing (not a photo), return photo_type: "unknown" with empty arrays

CRITICAL: Construction photos rarely show the full scope. Use these industry minimums when visible work suggests a project:
- If you see any concrete paving: assume MINIMUM 2,000 SF unless a smaller area is clearly bounded
- If you see curb & gutter: assume MINIMUM 500 LF
- If you see earthwork/grading: assume MINIMUM 500 CY
- If you see any framing: assume minimum room size of 200 SF
- If you see utility work: assume minimum 100 LF per visible run
- Quantity = 0 ONLY if the item is completely unrelated to what is visible
- unit_price_estimate must reflect 2025-2026 commercial construction rates:
  * Concrete paving (4" slab): $8-12/SF installed
  * Concrete curb & gutter: $25-40/LF installed
  * Earthwork (bulk excavation): $18-30/CY
  * Structural steel erection: $4-8/LB
  * CMU block wall (8"): $18-25/SF
  * Site utilities (4" pipe): $35-65/LF
  * Mobilization: included in overhead (do not list separately)
- ALWAYS populate the line_items array with every visible scope item and realistic unit prices`;

  try {
    const response = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
      },
      body: JSON.stringify({
        model: "claude-sonnet-4-6",
        max_tokens: 4096,
        messages: [
          {
            role: "user",
            content: [
              {
                type: "image",
                source: {
                  type: "base64",
                  media_type: normalizedMime,
                  data: imageBase64,
                },
              },
              { type: "text", text: prompt },
            ],
          },
        ],
      }),
    });

    if (!response.ok) {
      console.error(`[Photo Extraction] API error: ${response.status}`);
      return PHOTO_MOCK;
    }

    const data = await response.json();
    const text = data.content?.[0]?.text;
    if (!text) return PHOTO_MOCK;

    const result = parseAIJson<PhotoExtractionResult>(text);
    if (!result) return PHOTO_MOCK;
    console.log(`[Photo Extraction] type=${result.photo_type} areas=${result.estimated_areas.length} confidence=${result.confidence_pct}%`);
    return result;
  } catch (error) {
    console.error("[Photo Extraction] Error:", error);
    return PHOTO_MOCK;
  }
}

/**
 * Normalize MIME type — handles browser inconsistencies and missing types.
 */
export function normalizeMimeType(mimeType: string): string {
  if (!mimeType || mimeType === "application/octet-stream") return "image/jpeg";
  if (mimeType === "image/jpg") return "image/jpeg";
  return mimeType;
}

/**
 * Detect whether a file is a site/field photo vs a blueprint/CAD document.
 */
export function isPhotoFile(filename: string, mimeType: string): boolean {
  const ext = filename.split(".").pop()?.toLowerCase() ?? "";
  const photoExts = ["jpg", "jpeg", "png", "gif", "webp"];
  const docExts = ["pdf", "dwg", "dxf", "tiff", "tif"];

  if (docExts.includes(ext)) return false;
  if (photoExts.includes(ext)) {
    return true;
  }
  // Fallback to MIME type
  return mimeType.startsWith("image/");
}
