/**
 * JSON repair utilities for AI extraction responses.
 *
 * Claude sometimes returns truncated or malformed JSON, especially
 * on large documents. This module attempts to repair common issues
 * before parsing.
 */

/**
 * Attempt to repair and parse malformed JSON from AI responses.
 * Handles: trailing commas, truncated arrays/objects, unescaped strings.
 */
export function repairAndParseJSON<T = unknown>(raw: string): T | null {
  // Step 1: Try direct parse
  try {
    return JSON.parse(raw) as T;
  } catch {
    // Continue to repair
  }

  let text = raw.trim();

  // Step 2: Strip markdown code fences
  text = text.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "");

  // Step 3: Extract JSON object from surrounding text
  const objMatch = text.match(/\{[\s\S]*\}/);
  if (objMatch) {
    text = objMatch[0];
  }

  // Step 4: Try parse after extraction
  try {
    return JSON.parse(text) as T;
  } catch {
    // Continue to deeper repair
  }

  // Step 5: Fix trailing commas before closing brackets
  text = text.replace(/,\s*([}\]])/g, "$1");

  // Step 6: Fix truncated arrays — close any unclosed brackets
  const openBraces = (text.match(/{/g) || []).length;
  const closeBraces = (text.match(/}/g) || []).length;
  const openBrackets = (text.match(/\[/g) || []).length;
  const closeBrackets = (text.match(/\]/g) || []).length;

  // Remove any trailing incomplete object/value
  // Find last complete key-value pair or array element
  text = text.replace(/,\s*"[^"]*":\s*$/, ""); // trailing incomplete key
  text = text.replace(/,\s*"[^"]*":\s*"[^"]*$/, ""); // trailing incomplete string value
  text = text.replace(/,\s*\{[^}]*$/, ""); // trailing incomplete object in array
  text = text.replace(/,\s*"[^"]*$/, ""); // trailing incomplete string in array

  // Close unclosed brackets
  for (let i = 0; i < openBrackets - closeBrackets; i++) {
    text += "]";
  }
  for (let i = 0; i < openBraces - closeBraces; i++) {
    text += "}";
  }

  // Fix trailing commas again after repairs
  text = text.replace(/,\s*([}\]])/g, "$1");

  // Step 7: Try parse after repair
  try {
    const result = JSON.parse(text) as T;
    console.log("[JSON Repair] Successfully repaired malformed JSON");
    return result;
  } catch (e) {
    console.error("[JSON Repair] Could not repair JSON:", (e as Error).message);
    console.error("[JSON Repair] First 200 chars:", text.substring(0, 200));
    return null;
  }
}

/**
 * Validate an extraction result has the minimum required fields.
 * Returns a cleaned/defaulted version.
 */
export function validateExtractionResult(data: Record<string, unknown>): {
  rooms: Array<{
    name: string;
    area_sf: number;
    perimeter_lf: number;
    doors: number;
    windows: number;
    room_type: string;
  }>;
  materials_noted: string[];
  overall_dimensions: string;
  specs: string[];
  project_domain?: string;
  project_name_hint?: string;
  line_items?: Array<{
    description: string;
    quantity: number;
    unit: string;
    unit_price_estimate: number;
    confidence?: number;
    source_note?: string;
    flags?: string[];
  }>;
  warnings?: string[];
} {
  return {
    rooms: Array.isArray(data.rooms)
      ? (data.rooms as Array<Record<string, unknown>>).map((r) => ({
          name: String(r.name || "Unknown"),
          area_sf: Number(r.area_sf) || 0,
          perimeter_lf: Number(r.perimeter_lf) || 0,
          doors: Number(r.doors) || 0,
          windows: Number(r.windows) || 0,
          room_type: String(r.room_type || "other"),
        }))
      : [],
    materials_noted: Array.isArray(data.materials_noted)
      ? (data.materials_noted as string[]).map(String)
      : [],
    overall_dimensions: String(data.overall_dimensions || ""),
    specs: Array.isArray(data.specs) ? (data.specs as string[]).map(String) : [],
    project_domain: data.project_domain ? String(data.project_domain) : undefined,
    project_name_hint: data.project_name_hint ? String(data.project_name_hint) : undefined,
    line_items: Array.isArray(data.line_items)
      ? (data.line_items as Array<Record<string, unknown>>).map((li) => ({
          description: String(li.description || ""),
          quantity: Number(li.quantity) || 0,
          unit: String(li.unit || "LS"),
          unit_price_estimate: Number(li.unit_price_estimate) || 0,
          confidence: li.confidence != null ? Number(li.confidence) : undefined,
          source_note: li.source_note ? String(li.source_note) : undefined,
          flags: Array.isArray(li.flags) ? (li.flags as string[]).map(String) : undefined,
        }))
      : undefined,
    warnings: Array.isArray(data.warnings) ? (data.warnings as string[]).map(String) : undefined,
  };
}
