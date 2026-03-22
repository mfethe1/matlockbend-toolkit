/**
 * Civil/Utility Extraction — dedicated extraction for civil infrastructure projects.
 *
 * This replaces the residential "extract rooms and dimensions" approach with
 * one that understands pipe runs, manholes, crossings, and civil quantities.
 *
 * The $480K→$1.8M fix lives here: instead of trying to map sewer plans to
 * "kitchen square footage", we extract the actual civil quantities.
 */

import { renderPdfToImageBase64s, parseAIJson, buildImageContentBlock } from "./extraction";
import type { ExtractionResult } from "./extraction";

const CIVIL_EXTRACTION_PROMPT = `You are a senior civil/utility construction estimator with 20+ years of experience in sanitary sewer, storm drainage, water main, and site work projects.

You are analyzing a civil/utility construction plan, blueprint, or specification document.

Extract ALL construction quantities and return ONLY valid JSON (no markdown):

{
  "project_domain": "civil",
  "project_name_hint": "Descriptive project name from the title block or visible text",
  "overall_dimensions": "Brief project scope description",
  "specs": ["Key specifications visible on the plans"],
  "materials_noted": ["Pipe materials, sizes, classes visible"],
  "total_lot_count": <number of lots visible or mentioned, 0 if not a subdivision>,
  "lots": [
    {
      "name": "Lot 1",
      "area_sf": <lot area in sqft, estimate from scale if not labeled>,
      "lot_type": "residential" | "commercial" | "open_space" | "utility" | "road_row",
      "notes": "optional notes about this lot"
    }
  ],
  "line_items": [
    {
      "description": "Specific line item (e.g., '8in PVC SDR-26 sanitary sewer, 6-8ft depth')",
      "quantity": <number>,
      "unit": "LF" | "EA" | "VF" | "CY" | "TN" | "SF" | "SY" | "LS",
      "unit_price_estimate": <installed cost per unit in 2025-2026 dollars>,
      "confidence": <0-100>,
      "source_note": "How you determined this quantity (e.g., 'Scaled from plan sheet C-3')",
      "flags": []
    }
  ]
}

CIVIL EXTRACTION RULES:

PIPE RUNS:
- Extract each pipe segment by diameter, material, and depth range
- 8" PVC SDR-26 sanitary sewer: $32-85/LF depending on depth (0-6ft=$32-42, 6-10ft=$42-55, 10-14ft=$55-72, 14-16ft=$72-85)
- 8" DIP sanitary sewer: $42-55/LF by depth
- 6" PVC lateral: $30-45/LF
- Storm drain RCP: 12"=$52/LF, 15"=$62/LF, 18"=$74/LF, 24"=$96/LF
- Water main DIP: 6"=$54/LF, 8"=$66/LF, 12"=$96/LF

MANHOLES:
- 48" manhole: $1,850/EA base + $310/VF for depth
- Storm manhole 4ft: ~$3,700/EA
- Frame & cover: included in base EA price
- Count manholes from plan view — each circle/diamond symbol is one

CROSSINGS:
- Jack & bore: $300-500/LF (major cost item — don't miss these)
- Directional drill: $200-400/LF depending on diameter

EARTHWORK:
- Trench excavation is typically included in pipe LF price
- Dewatering: if noted, $5,000-25,000/LS depending on duration
- Bedding material: $22-35/TN

TESTING & INSPECTION:
- CCTV inspection: $2-4/LF
- Air testing: $200-400/test
- Mandrel testing: $2-3/LF

GENERAL:
- Mobilization: typically 3-6% of direct cost
- Erosion control / SWPPP: itemize silt fence, inlet protection
- MOT (Maintenance of Traffic): $3,000-15,000/LS
- Bonds & insurance: 2-3% of total
- As-builts: $3,000-8,000/LS
- Contingency: 5-10% depending on scope clarity

CRITICAL RULES:
- NEVER use residential pricing for civil work (indoor PVC ≠ sewer main)
- Total a typical sanitary sewer project at $150-250/LF all-in (direct + indirects)
- If you see manholes every 300-400ft, that's standard spacing — count them
- Profile views show depth — use depth to adjust pipe pricing
- Plan views show alignment — measure/scale lengths from these
- Always include mobilization, bonds, erosion control, and testing as separate line items
- If quantities aren't clear, estimate conservatively and flag confidence < 60

LOT EXTRACTION:
- If this is a subdivision plan, extract ALL numbered lots visible on the plan sheets
- Count lots from the lot plan/plat sheets — numbered lots are the primary indicator
- For each lot, estimate the area in sqft from the scale bar (typical residential = 6,000-12,000 SF)
- If lots are too numerous (>50), extract the first 20 and set total_lot_count to the full count
- Lot types: "residential" for house lots, "open_space" for parks/common areas, "utility" for pump stations/detention, "road_row" for right-of-way
- If no lots are visible (pure utility project), set lots to empty array and total_lot_count to 0`;

/**
 * Extract civil/utility construction data using Claude Vision.
 */
export async function extractCivilProject(
  imageBase64: string,
  mimeType: string,
  context?: string
): Promise<ExtractionResult> {
  const apiKey = process.env.ANTHROPIC_API_KEY;

  if (!apiKey) {
    console.log("[Civil Extraction] No API key, returning empty result");
    return {
      rooms: [],
      materials_noted: [],
      overall_dimensions: "Civil project (no API key for extraction)",
      specs: [],
      line_items: [],
      project_domain: "civil",
    };
  }

  const contextBlock = context ? `
File context: ${context}` : "";
  const prompt = CIVIL_EXTRACTION_PROMPT + contextBlock;

  try {
    const imageFrames = mimeType === "application/pdf"
      ? await renderPdfToImageBase64s(imageBase64, "document.pdf")
      : [imageBase64];

    const merged = {
      materials_noted: [] as string[],
      overall_dimensions: [] as string[],
      specs: [] as string[],
      line_items: [] as any[],
      lots: [] as any[],
      total_lot_count: 0,
      project_name_hint: [] as string[],
    };

    const geminiKey = process.env.GEMINI_API_KEY;

    // Process all chunks concurrently to avoid 524 Cloudflare timeouts
    const chunkPromises = imageFrames.map(async (frame, page) => {
      // Try Claude first
      let text: string | null = null;

      const claudeRes = await fetch("https://api.anthropic.com/v1/messages", {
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
            content: [buildImageContentBlock(frame), { type: "text", text: prompt }],
          }],
        }),
      });

      if (claudeRes.ok) {
        const d = await claudeRes.json();
        text = d.content?.[0]?.text ?? null;
      } else {
        const errBody = await claudeRes.text();
        const isFormatError = errBody.includes("Could not process PDF") || errBody.includes("invalid_request");
        console.warn(`[Civil Extraction] Claude chunk ${page + 1} failed (${claudeRes.status})${isFormatError ? " — trying Gemini fallback" : ""}`);

        // Gemini fallback for PDF format errors
        if (isFormatError && geminiKey && frame.startsWith("__PDF_NATIVE__:")) {
          try {
            const pdfBase64 = frame.slice("__PDF_NATIVE__:".length);
            const geminiRes = await fetch(
              `https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent?key=${geminiKey}`,
              {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  contents: [{
                    parts: [
                      { text: prompt },
                      { inlineData: { mimeType: "application/pdf", data: pdfBase64 } },
                    ],
                  }],
                  generationConfig: { responseMimeType: "application/json" },
                }),
              }
            );
            if (geminiRes.ok) {
              const gd = await geminiRes.json();
              text = gd.candidates?.[0]?.content?.parts?.[0]?.text ?? null;
              if (text) console.log(`[Civil Extraction] Gemini fallback succeeded for chunk ${page + 1}`);
            }
          } catch (gErr) {
            console.warn(`[Civil Extraction] Gemini fallback also failed:`, gErr);
          }
        }
      }

      return { page, text };
    });

    const chunkResults = await Promise.all(chunkPromises);

    for (const { page, text } of chunkResults) {
      if (!text) continue;

      const parsed = parseAIJson<any>(text);
      if (!parsed) continue;
      merged.materials_noted.push(...(parsed.materials_noted ?? []));
      if (parsed.overall_dimensions) {
        merged.overall_dimensions.push(`page-${page + 1}: ${parsed.overall_dimensions}`);
      }
      merged.specs.push(...(parsed.specs ?? []));
      if (parsed.project_name_hint) merged.project_name_hint.push(parsed.project_name_hint);
      if (Array.isArray(parsed.line_items)) {
        merged.line_items.push(...parsed.line_items);
      }
      if (Array.isArray(parsed.lots)) {
        merged.lots.push(...parsed.lots);
      }
      if (parsed.total_lot_count && parsed.total_lot_count > merged.total_lot_count) {
        merged.total_lot_count = parsed.total_lot_count;
      }
    }

    // Deduplicate lots by name
    const lotMap = new Map<string, any>();
    for (const lot of merged.lots) {
      const key = (lot.name || "").toLowerCase().replace(/\s+/g, "");
      if (!lotMap.has(key)) lotMap.set(key, lot);
    }
    const uniqueLots = Array.from(lotMap.values());
    const totalLotCount = Math.max(merged.total_lot_count, uniqueLots.length);

    const result: ExtractionResult = {
      rooms: [], // civil projects don't have "rooms"
      materials_noted: merged.materials_noted,
      overall_dimensions: merged.overall_dimensions[0] ?? "Civil/Utility Project",
      specs: merged.specs,
      line_items: merged.line_items.map((li: any) => ({
        description: li.description,
        quantity: li.quantity ?? 0,
        unit: li.unit ?? "LS",
        unit_price_estimate: li.unit_price_estimate ?? 0,
        confidence: li.confidence ?? 50,
        source_note: li.source_note ?? "",
        flags: li.flags ?? [],
      })),
      lots: uniqueLots.map((lot: any) => ({
        name: lot.name || "Unknown Lot",
        area_sf: lot.area_sf ?? 7500,
        lot_type: lot.lot_type ?? "residential",
        notes: lot.notes,
      })),
      total_lot_count: totalLotCount > 0 ? totalLotCount : undefined,
      project_name_hint: merged.project_name_hint[0],
      project_domain: "civil",
    };

    console.log(
      `[Civil Extraction] Extracted ${result.line_items?.length ?? 0} line items, ` +
      `domain=civil, project="${result.project_name_hint}"`
    );

    return result;
  } catch (error) {
    console.error("[Civil Extraction] Error:", error);
    return emptyCivilResult();
  }
}


function emptyCivilResult(): ExtractionResult {
  return {
    rooms: [],
    materials_noted: [],
    overall_dimensions: "Civil project (extraction failed)",
    specs: [],
    line_items: [],
    project_domain: "civil",
  };
}
