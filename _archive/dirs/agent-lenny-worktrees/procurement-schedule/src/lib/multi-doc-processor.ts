/**
 * Multi-Document Iterative Processing Engine
 *
 * Architecture: Iterative Refinement Pipeline
 *   Doc 1 (Floor Plan) → Extract → ProjectModel v1
 *   Doc 2 (Spec Sheet) → Extract with context of v1 → ProjectModel v2
 *   Doc 3 (Elevation)  → Extract with context of v2 → ProjectModel v3
 *   Final Synthesis    → Generate single estimate from vN
 *
 * Why iterative vs parallel:
 *   - Spec sheets can override floor plan dimensions/materials
 *   - Elevation drawings add exterior data not visible in floor plans
 *   - Structural drawings add foundation specs
 *   - Conflicts are naturally detected during merging
 *   - Each document's contribution is tracked (provenance)
 *
 * DWG handling:
 *   - DXF: ezdxf Python parser (geometry extraction)
 *   - DWG: Convert to DXF via ezdxf recover mode OR rasterize → vision API
 */

import type { ExtractionResult, ExtractedRoom } from "./extraction";
import { extractFromPhoto, photoToExtractionResult } from "./extraction";

// ─── Document Types ─────────────────────────────────────────────────────────

export type DocType =
  | "floor_plan"     // primary layout document — rooms, dimensions
  | "elevation"      // exterior views — heights, roofline, exterior materials
  | "spec_sheet"     // material/system specifications
  | "structural"     // foundation, beams, framing details
  | "material_schedule" // finish schedule, material quantities
  | "site_plan"      // lot layout, setbacks, utilities
  | "section_cut"    // cross-sections — wall assembly, ceiling heights
  | "cad_geometry"   // DWG/DXF — raw geometry, may contain any of the above
  | "photo"          // site/existing-conditions photo
  | "unknown";

// ─── Conflict Detection ──────────────────────────────────────────────────────

export interface SpecConflict {
  field: string;         // "Concrete PSI" | "Insulation R-value" | "Wire gauge"
  docA: string;          // filename that set the value
  docB: string;          // filename that changed the value
  valueA: string;
  valueB: string;
  severity: "low" | "medium" | "high";
  resolved: boolean;     // true = higher-priority doc wins; false = needs human review
  resolution?: string;   // e.g., "spec_sheet overrides floor_plan"
}

// ─── Project Model ───────────────────────────────────────────────────────────

export interface DocumentContribution {
  filename: string;
  docType: DocType;
  processingOrder: number;
  roomsAdded: string[];
  roomsUpdated: string[];
  materialsAdded: string[];
  specsAdded: string[];
  conflictsRaised: SpecConflict[];
  notes: string[];
}

export interface ProjectModel {
  mergedExtraction: ExtractionResult;
  documentContributions: DocumentContribution[];
  conflicts: SpecConflict[];
  primaryDocType: DocType;
  processingLog: string[];
}

// ─── Processing File ─────────────────────────────────────────────────────────

export interface ProcessingFile {
  filename: string;
  mimeType: string;
  base64: string;       // for vision API
  buffer?: Buffer;       // for CAD parser
  isCad: boolean;
  size: number;
}

// ─── Progress Events (SSE) ───────────────────────────────────────────────────

export type ProgressEvent =
  | { type: "classify";  file: string; docType: DocType; index: number; total: number }
  | { type: "extracting"; file: string; index: number; total: number }
  | { type: "merging";   file: string; index: number; total: number }
  | { type: "conflict";  conflict: SpecConflict }
  | { type: "synthesizing" }
  | { type: "complete";  model: ProjectModel }
  | { type: "error";     file: string; message: string };

// ─── Document Type Priority (for conflict resolution) ────────────────────────

const DOC_TYPE_PRIORITY: Record<DocType, number> = {
  spec_sheet:        10,  // highest — spec sheets are authoritative
  structural:         9,
  material_schedule:  8,
  section_cut:        7,
  floor_plan:         6,  // primary geometry source
  elevation:          5,
  cad_geometry:       4,
  site_plan:          3,
  photo:              2,
  unknown:            1,
};

// ─── Classify Document Type ───────────────────────────────────────────────────

/**
 * Classify document type from filename and MIME type.
 * Calls Claude Vision for ambiguous cases.
 */
export async function classifyDocument(
  filename: string,
  mimeType: string,
  base64: string
): Promise<DocType> {
  const lower = filename.toLowerCase();

  // Fast path: filename heuristics
  if (lower.includes("spec") || lower.includes("specification")) return "spec_sheet";
  if (lower.includes("elevation") || lower.includes("elev")) return "elevation";
  if (lower.includes("structural") || lower.includes("struct")) return "structural";
  if (lower.includes("site") || lower.includes("survey")) return "site_plan";
  if (lower.includes("section") || lower.includes("sect")) return "section_cut";
  if (lower.includes("schedule") || lower.includes("finish")) return "material_schedule";
  if (lower.includes("floor") || lower.includes("plan") || lower.includes("layout")) return "floor_plan";
  if (lower.includes("photo") || lower.includes("img") || lower.includes("pic")) return "photo";
  if (lower.match(/\.(dwg|dxf)$/)) return "cad_geometry";
  // Image extensions without a clear name → classify via LLM; if no key, default to photo
  if (lower.match(/\.(jpg|jpeg|png|gif|webp)$/) && !lower.match(/floor|plan|elev|arch|civil|struct|spec|section|layout/)) {
    // Will fall through to LLM classification below; if that fails, caller gets "unknown"
    // but we handle photo routing in extractWithContext based on mimeType as a safety net
  }

  // For images/PDFs without a clear name, ask Claude to classify
  if (!mimeType.includes("pdf") && base64.length > 0) {
    try {
      const apiKey = process.env.ANTHROPIC_API_KEY;
      if (!apiKey) return "unknown";

      const res = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-api-key": apiKey,
          "anthropic-version": "2023-06-01",
        },
        body: JSON.stringify({
          model: "claude-haiku-4-20250514",
          max_tokens: 50,
          messages: [{
            role: "user",
            content: [
              { type: "image", source: { type: "base64", media_type: mimeType, data: base64 } },
              { type: "text", text: `Classify this construction document. Reply with ONLY one of these exact values:
floor_plan | elevation | spec_sheet | structural | material_schedule | site_plan | section_cut | photo | unknown` }
            ]
          }]
        })
      });

      if (res.ok) {
        const data = await res.json();
        const text = (data.content?.[0]?.text || "").trim().toLowerCase() as DocType;
        if (DOC_TYPE_PRIORITY[text] !== undefined) return text;
      }
    } catch {
      // Classification failed, fall through
    }
  }

  return "unknown";
}

// ─── Extract With Context ─────────────────────────────────────────────────────

/**
 * Extract construction data from a document, with awareness of what's
 * already been discovered from previous documents.
 */
export async function extractWithContext(
  file: ProcessingFile,
  currentModel: ProjectModel | null,
  docType: DocType
): Promise<ExtractionResult> {
  const apiKey = process.env.ANTHROPIC_API_KEY;

  // Build context string from current model
  const contextBlock = currentModel && currentModel.mergedExtraction.rooms.length > 0
    ? `
CURRENT PROJECT STATE (from previous documents):
- Rooms identified: ${currentModel.mergedExtraction.rooms.map(r => `${r.name} (${r.area_sf} SF)`).join(", ")}
- Total area: ${currentModel.mergedExtraction.rooms.reduce((s, r) => s + r.area_sf, 0)} SF
- Materials noted: ${currentModel.mergedExtraction.materials_noted.slice(0, 8).join("; ")}
- Specs: ${currentModel.mergedExtraction.specs.slice(0, 6).join("; ")}
- Overall: ${currentModel.mergedExtraction.overall_dimensions}

This is document ${currentModel.documentContributions.length + 1} being processed.
Focus on what is NEW or DIFFERENT compared to the above.`
    : "This is the first document being processed for this project.";

  const docTypeGuidance: Record<DocType, string> = {
    floor_plan: "Extract all room dimensions, layout, doors, windows, and spatial relationships.",
    elevation: "Extract exterior dimensions, wall heights, roof pitch, exterior materials, and window/door placement from the exterior view.",
    spec_sheet: "Extract material specifications, PSI ratings, R-values, grades, gauges, and system requirements. These values are authoritative.",
    structural: "Extract foundation type, beam sizes, column locations, load-bearing wall positions, and structural specifications.",
    material_schedule: "Extract finish materials for each room/area, quantities, and product specifications.",
    site_plan: "Extract lot dimensions, setbacks, site utilities, grading, and site improvements.",
    section_cut: "Extract wall assembly details, insulation specifications, ceiling heights, and floor assembly information.",
    cad_geometry: "This is a CAD file. Extract all room areas, dimensions, and any text annotations visible in the drawing.",
    photo: "This appears to be a site photo. Extract observable existing conditions, materials, and any visible defects or constraints.",
    unknown: "Extract any construction-relevant information including rooms, materials, specifications, and dimensions.",
  };

  const prompt = `You are a senior construction estimator analyzing a ${docType.replace("_", " ")} document.

${contextBlock}

DOCUMENT TYPE: ${docType.replace("_", " ")} — ${docTypeGuidance[docType]}

Extract all construction-relevant data and return ONLY valid JSON with this structure:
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
  "specs": ["spec 1", "spec 2"]
}

Rules:
- Return empty arrays if a field is not applicable for this document type
- For spec_sheets: put ALL specifications in the specs array (e.g., "Concrete: 4000 PSI", "Rebar: Grade 60")  
- For elevations: put wall heights, roof pitch in specs; exterior materials in materials_noted
- Be specific with numbers (e.g., "Concrete: 3000 PSI" not just "concrete")
- Do NOT duplicate rooms already in the project state — only add new or corrected rooms`;

  if (!apiKey) {
    console.log(`[MultiDoc] No API key, returning empty extraction for ${file.filename}`);
    return { rooms: [], materials_noted: [], overall_dimensions: "", specs: [] };
  }

  // Photo files: use photo-specific extraction pipeline
  // Also catches image MIMEs classified as "unknown" when no API key is available
  const isImageMime = /^image\/(jpeg|jpg|png|gif|webp)$/i.test(file.mimeType);
  if (docType === "photo" || (isImageMime && !file.isCad && (docType === "unknown"))) {
    console.log(`[MultiDoc] Photo detected: ${file.filename} — using photo extraction`);
    try {
      const photoResult = await extractFromPhoto(file.base64, file.mimeType, file.filename);
      const extracted = photoToExtractionResult(photoResult);
      currentModel?.processingLog?.push(`[Photo] ${file.filename}: ${photoResult.photo_type}, ${photoResult.estimated_areas.length} areas, confidence ${photoResult.confidence_pct}%`);
      return extracted;
    } catch (e) {
      console.error("[MultiDoc] Photo extraction error:", e);
      return { rooms: [], materials_noted: [], overall_dimensions: `Photo: ${file.filename}`, specs: [] };
    }
  }

  // CAD files: use geometry data as text input instead of vision
  if (file.isCad) {
    // For CAD files the buffer was pre-parsed by Python; base64 contains the JSON summary
    // We pass the JSON summary as text to Claude instead of an image
    try {
      const cadSummary = Buffer.from(file.base64, "base64").toString("utf-8");
      const res = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-api-key": apiKey,
          "anthropic-version": "2023-06-01",
        },
        body: JSON.stringify({
          model: "claude-haiku-4-20250514",
          max_tokens: 2048,
          messages: [{
            role: "user",
            content: `${prompt}\n\nCAD FILE GEOMETRY DATA:\n${cadSummary}`
          }]
        })
      });

      if (res.ok) {
        const data = await res.json();
        const text = data.content?.[0]?.text || "";
        const match = text.match(/\{[\s\S]*\}/);
        if (match) return JSON.parse(match[0]) as ExtractionResult;
      }
    } catch (e) {
      console.error("[MultiDoc] CAD extraction error:", e);
    }
    return { rooms: [], materials_noted: [], overall_dimensions: `CAD File: ${file.filename}`, specs: [] };
  }

  // Image/PDF: vision API
  try {
    const res = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
      },
      body: JSON.stringify({
        model: "claude-sonnet-4-6",
        max_tokens: 4096,
        messages: [{
          role: "user",
          content: [
            { type: "image", source: { type: "base64", media_type: file.mimeType, data: file.base64 } },
            { type: "text", text: prompt }
          ]
        }]
      })
    });

    if (!res.ok) {
      console.error(`[MultiDoc] Vision API error: ${res.status}`);
      return { rooms: [], materials_noted: [], overall_dimensions: "", specs: [] };
    }

    const data = await res.json();
    const text = data.content?.[0]?.text || "";
    const match = text.match(/\{[\s\S]*\}/);
    if (!match) return { rooms: [], materials_noted: [], overall_dimensions: "", specs: [] };

    return JSON.parse(match[0]) as ExtractionResult;
  } catch (e) {
    console.error(`[MultiDoc] Extraction error for ${file.filename}:`, e);
    return { rooms: [], materials_noted: [], overall_dimensions: "", specs: [] };
  }
}

// ─── Spec Conflict Detection ──────────────────────────────────────────────────

const SPEC_PATTERNS: Array<{ pattern: RegExp; field: string; severity: "low" | "medium" | "high" }> = [
  { pattern: /(\d+)\s*psi/i, field: "Concrete PSI", severity: "high" },
  { pattern: /r[- ]?(\d+)/i, field: "Insulation R-value", severity: "medium" },
  { pattern: /(\d+)\s*gauge/i, field: "Wire Gauge", severity: "medium" },
  { pattern: /grade\s*(\d+)/i, field: "Rebar Grade", severity: "high" },
  { pattern: /(\d+)a\s*(?:service|panel|circuit)/i, field: "Electrical Service", severity: "medium" },
  { pattern: /(\d+)\s*gal(?:lon)?/i, field: "Tank/Vessel Capacity", severity: "low" },
  { pattern: /(\d+(?:\.\d+)?)\s*(?:tons?|btu)/i, field: "HVAC Capacity", severity: "medium" },
];

export function detectSpecConflicts(
  existingSpecs: string[],
  newSpecs: string[],
  existingDocName: string,
  newDocName: string,
  existingDocType: DocType,
  newDocType: DocType
): SpecConflict[] {
  const conflicts: SpecConflict[] = [];

  for (const { pattern, field, severity } of SPEC_PATTERNS) {
    for (const existing of existingSpecs) {
      const existingMatch = existing.match(pattern);
      if (!existingMatch) continue;

      for (const incoming of newSpecs) {
        const incomingMatch = incoming.match(pattern);
        if (!incomingMatch) continue;

        if (existingMatch[1] !== incomingMatch[1]) {
          const existingPriority = DOC_TYPE_PRIORITY[existingDocType];
          const newPriority = DOC_TYPE_PRIORITY[newDocType];
          const resolved = existingPriority !== newPriority;
          const winner = newPriority > existingPriority ? newDocName : existingDocName;

          conflicts.push({
            field,
            docA: existingDocName,
            docB: newDocName,
            valueA: existingMatch[1],
            valueB: incomingMatch[1],
            severity,
            resolved,
            resolution: resolved ? `${winner} takes priority (higher document authority)` : undefined,
          });
        }
      }
    }
  }

  return conflicts;
}

// ─── Merge Extractions ────────────────────────────────────────────────────────

function fuzzyRoomMatch(a: ExtractedRoom, b: ExtractedRoom): boolean {
  const normalize = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  const an = normalize(a.name);
  const bn = normalize(b.name);
  if (an === bn) return true;
  // Check if one contains the other (e.g., "Master Bedroom" vs "Master Bed")
  if (an.length > 4 && bn.includes(an)) return true;
  if (bn.length > 4 && an.includes(bn)) return true;
  // Same room type and similar area (within 20%)
  if (a.room_type === b.room_type && a.area_sf > 0 && b.area_sf > 0) {
    const ratio = Math.min(a.area_sf, b.area_sf) / Math.max(a.area_sf, b.area_sf);
    if (ratio > 0.8) return true;
  }
  return false;
}

interface MergeResult {
  merged: ExtractionResult;
  roomsAdded: string[];
  roomsUpdated: string[];
  materialsAdded: string[];
  specsAdded: string[];
}

export function mergeExtractions(
  base: ExtractionResult,
  addition: ExtractionResult,
  additionDocType: DocType,
  baseDocType: DocType
): MergeResult {
  const roomsAdded: string[] = [];
  const roomsUpdated: string[] = [];
  const materialsAdded: string[] = [];
  const specsAdded: string[] = [];

  // ── Rooms ──
  const mergedRooms = [...base.rooms];

  for (const newRoom of addition.rooms) {
    const existingIdx = mergedRooms.findIndex(r => fuzzyRoomMatch(r, newRoom));

    if (existingIdx === -1) {
      // New room — add it
      mergedRooms.push(newRoom);
      roomsAdded.push(newRoom.name);
    } else {
      // Existing room — take the more complete version
      const existing = mergedRooms[existingIdx];
      const isMoreComplete =
        (newRoom.area_sf > 0 && newRoom.area_sf > existing.area_sf) ||
        (newRoom.perimeter_lf > 0 && newRoom.perimeter_lf > existing.perimeter_lf) ||
        DOC_TYPE_PRIORITY[additionDocType] > DOC_TYPE_PRIORITY[baseDocType];

      if (isMoreComplete) {
        mergedRooms[existingIdx] = {
          ...existing,
          // Take the better values
          area_sf: newRoom.area_sf > 0 ? newRoom.area_sf : existing.area_sf,
          perimeter_lf: newRoom.perimeter_lf > 0 ? newRoom.perimeter_lf : existing.perimeter_lf,
          doors: newRoom.doors > 0 ? newRoom.doors : existing.doors,
          windows: newRoom.windows > 0 ? newRoom.windows : existing.windows,
        };
        roomsUpdated.push(existing.name);
      }
    }
  }

  // ── Materials ──
  const existingMaterials = new Set(base.materials_noted.map(m => m.toLowerCase().trim()));
  const mergedMaterials = [...base.materials_noted];
  for (const mat of addition.materials_noted) {
    if (!existingMaterials.has(mat.toLowerCase().trim())) {
      mergedMaterials.push(mat);
      materialsAdded.push(mat);
    }
  }

  // ── Specs ──
  const existingSpecs = new Set(base.specs.map(s => s.toLowerCase().trim()));
  const mergedSpecs = [...base.specs];
  for (const spec of addition.specs) {
    // Check if a matching spec pattern already exists
    const specLower = spec.toLowerCase().trim();
    const isDuplicate = [...existingSpecs].some(existing => {
      // Consider duplicate if they share the same leading keyword (e.g., "concrete: ...")
      const existingKey = existing.split(":")[0].trim();
      const newKey = specLower.split(":")[0].trim();
      return existingKey === newKey || (existingKey.length > 4 && specLower.includes(existingKey));
    });

    if (!isDuplicate) {
      mergedSpecs.push(spec);
      existingSpecs.add(specLower);
      specsAdded.push(spec);
    } else if (DOC_TYPE_PRIORITY[additionDocType] > DOC_TYPE_PRIORITY[baseDocType]) {
      // Higher-priority document overrides spec
      const idx = mergedSpecs.findIndex(s => {
        const key = s.toLowerCase().split(":")[0].trim();
        return specLower.includes(key);
      });
      if (idx !== -1) {
        mergedSpecs[idx] = spec;
        specsAdded.push(`[override] ${spec}`);
      }
    }
  }

  // ── Overall dimensions ──
  // Prefer floor_plan or structural for overall dimensions
  const preferNewDimensions =
    addition.overall_dimensions &&
    (!base.overall_dimensions || DOC_TYPE_PRIORITY[additionDocType] > DOC_TYPE_PRIORITY[baseDocType]);

  return {
    merged: {
      rooms: mergedRooms,
      materials_noted: mergedMaterials,
      overall_dimensions: preferNewDimensions ? addition.overall_dimensions : base.overall_dimensions,
      specs: mergedSpecs,
    },
    roomsAdded,
    roomsUpdated,
    materialsAdded,
    specsAdded,
  };
}

// ─── Main Processing Pipeline ─────────────────────────────────────────────────

export async function* processDocuments(
  files: ProcessingFile[]
): AsyncGenerator<ProgressEvent> {
  const model: ProjectModel = {
    mergedExtraction: { rooms: [], materials_noted: [], overall_dimensions: "", specs: [] },
    documentContributions: [],
    conflicts: [],
    primaryDocType: "unknown",
    processingLog: [],
  };

  let lastDocType: DocType = "unknown";

  for (let i = 0; i < files.length; i++) {
    const file = files[i];

    // 1. Classify
    const docType = await classifyDocument(file.filename, file.mimeType, file.base64);

    yield { type: "classify", file: file.filename, docType, index: i + 1, total: files.length };

    if (i === 0 || DOC_TYPE_PRIORITY[docType] > DOC_TYPE_PRIORITY[model.primaryDocType]) {
      model.primaryDocType = docType;
    }

    model.processingLog.push(`[${i + 1}/${files.length}] ${file.filename} → classified as ${docType}`);

    // 2. Extract
    yield { type: "extracting", file: file.filename, index: i + 1, total: files.length };

    let extraction: ExtractionResult;
    try {
      extraction = await extractWithContext(file, i > 0 ? model : null, docType);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Extraction failed";
      yield { type: "error", file: file.filename, message };
      model.processingLog.push(`[${i + 1}/${files.length}] ERROR: ${message}`);
      continue;
    }

    // 3. Detect conflicts
    const newConflicts = detectSpecConflicts(
      model.mergedExtraction.specs,
      extraction.specs,
      model.documentContributions[model.documentContributions.length - 1]?.filename ?? "previous",
      file.filename,
      lastDocType,
      docType
    );

    for (const conflict of newConflicts) {
      model.conflicts.push(conflict);
      yield { type: "conflict", conflict };
      model.processingLog.push(`[CONFLICT] ${conflict.field}: ${conflict.valueA} (${conflict.docA}) vs ${conflict.valueB} (${conflict.docB})`);
    }

    // 4. Merge
    yield { type: "merging", file: file.filename, index: i + 1, total: files.length };

    const mergeResult = mergeExtractions(
      model.mergedExtraction,
      extraction,
      docType,
      lastDocType
    );

    model.mergedExtraction = mergeResult.merged;
    model.documentContributions.push({
      filename: file.filename,
      docType,
      processingOrder: i + 1,
      roomsAdded: mergeResult.roomsAdded,
      roomsUpdated: mergeResult.roomsUpdated,
      materialsAdded: mergeResult.materialsAdded,
      specsAdded: mergeResult.specsAdded,
      conflictsRaised: newConflicts,
      notes: [],
    });

    model.processingLog.push(
      `[${i + 1}/${files.length}] Merged: +${mergeResult.roomsAdded.length} rooms, +${mergeResult.materialsAdded.length} materials, +${mergeResult.specsAdded.length} specs`
    );

    lastDocType = docType;
  }

  yield { type: "synthesizing" };
  model.processingLog.push("Synthesis complete — estimate engine will run on merged model");

  yield { type: "complete", model };
}
