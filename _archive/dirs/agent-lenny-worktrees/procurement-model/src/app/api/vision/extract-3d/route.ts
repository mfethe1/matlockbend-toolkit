import { NextRequest, NextResponse } from "next/server";
import { parseAIJson, renderPdfToImageBase64s } from "@/lib/extraction";
import { validateUSAGeoreferencing, buildBoundingBoxFallback } from "@/lib/world-model-utils";

export const dynamic = "force-dynamic";

export interface SiteLotRecord {
  id: string;
  name: string;
  lotNumber?: string;
  areaSqFt?: number;
  phase?: string;
  block?: string;
  zone?: string;
  polygon: [number, number][];
  centroid?: [number, number];
  areaEstimateSqFt?: number;
}

export interface UtilityLine {
  type: "water" | "sewer" | "electric" | "gas" | "storm" | "unknown";
  points: [number, number][];
  label?: string;
}

interface GeminiRawLot {
  name: string;
  lotNumber?: string;
  area?: number;
  areaSqFt?: number;
  area_estimate?: number;
  phase?: string;
  block?: string;
  zone?: string;
  polygon?: [number, number][];
}

interface Vision3DExtractionResponse {
  lots: SiteLotRecord[];
  utilityLines: UtilityLine[];
  version: string;
  source: "gemini-3.1-pro" | "fallback";
  model: string;
}

function normalizeLot(
  raw: GeminiRawLot,
  fallbackIndex: number,
  fallbackPolygon?: [number, number][]
): SiteLotRecord {
  const safeName = (raw?.name || `Lot ${fallbackIndex + 1}`).trim();
  const slug =
    safeName
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || `lot-${fallbackIndex + 1}`;

  const rawPoly =
    raw.polygon
      ?.filter((p): p is [number, number] => Array.isArray(p) && p.length === 2)
      .map((p) => [p[0] / 5, p[1] / 5] as [number, number]) || [];

  // a) Fallback: if polygon extraction empty/null → use bounding-box estimation
  const scaledPolygon: [number, number][] =
    rawPoly.length >= 3
      ? rawPoly
      : fallbackPolygon ?? [
          [(fallbackIndex * 8 + 2) / 5, 0],
          [(fallbackIndex * 8 + 6) / 5, 0],
          [(fallbackIndex * 8 + 6) / 5, 4 / 5],
          [(fallbackIndex * 8 + 2) / 5, 4 / 5],
        ];

  const area = raw.area ?? raw.areaSqFt ?? raw.area_estimate;

  return {
    id: `lot-${slug}`,
    name: safeName,
    lotNumber: raw.lotNumber,
    areaSqFt: area,
    phase: raw.phase,
    block: raw.block,
    zone: raw.zone,
    polygon: scaledPolygon,
    areaEstimateSqFt: area,
    centroid: scaledPolygon.length
      ? [
          scaledPolygon.reduce((sum, p) => sum + p[0], 0) / scaledPolygon.length,
          scaledPolygon.reduce((sum, p) => sum + p[1], 0) / scaledPolygon.length,
        ]
      : undefined,
  };
}

// ─── Gemini API helper ────────────────────────────────────────────────────────
async function callGemini(
  geminiKey: string,
  prompt: string,
  imageBase64: string,
  mimeType: string
): Promise<string> {
  const response = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-pro:generateContent?key=${geminiKey}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contents: [
          {
            parts: [
              { text: prompt },
              { inlineData: { mimeType, data: imageBase64 } },
            ],
          },
        ],
        generationConfig: { responseMimeType: "application/json" },
      }),
    }
  );
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Gemini API error: ${response.status} ${errorText}`);
  }
  const result = await response.json();
  return result.candidates?.[0]?.content?.parts?.[0]?.text || '{"lots":[]}';
}

// ─── Utility extraction with retry (c) ───────────────────────────────────────
const UTILITY_PROMPT_FULL = `You are a civil/site-plan parser. Return ONLY valid JSON.

{
  "utilityLines": [
    {
      "type": "water|sewer|electric|gas|storm|unknown",
      "label": "12\\" Water Main",
      "points": [[x1,y1],[x2,y2]]
    }
  ]
}

Rules:
- Coordinates in 0..1000 normalized units.
- Return only valid JSON, no code fences.`;

const UTILITY_PROMPT_SIMPLE = `Return JSON listing any utility lines visible in this site plan.
{"utilityLines":[{"type":"water|sewer|electric|gas|storm|unknown","points":[[x1,y1],[x2,y2]]}]}
Only valid JSON, no prose.`;

async function extractUtilitiesWithRetry(
  geminiKey: string,
  imageBase64: string,
  mimeType: string
): Promise<UtilityLine[]> {
  for (const prompt of [UTILITY_PROMPT_FULL, UTILITY_PROMPT_SIMPLE]) {
    try {
      const text = await callGemini(geminiKey, prompt, imageBase64, mimeType);
      const parsed = parseAIJson<{ utilityLines: UtilityLine[] }>(text);
      const lines = parsed?.utilityLines ?? [];
      if (lines.length > 0) return lines;
    } catch {
      // retry with simplified prompt
    }
  }
  return [];
}

const LOT_PROMPT = `You are a civil/site-plan parser. Analyze the plan and return strict JSON only.

Return object shape:
{
  "lots": [
    {
      "name": "Lot 1",
      "lotNumber": "1",
      "areaSqFt": 8500,
      "phase": "Phase 1",
      "block": "A",
      "zone": "Residential",
      "polygon": [[x1, y1], [x2, y2], [x3, y3]]
    }
  ]
}

Rules:
- Only include geometry you can confidently infer.
- Coordinates MUST be numeric and use 0..1000 normalized units.
- Return only valid JSON, no code fences, no prose.
- Prefer polygon vertex order around lot boundary.
`;

/**
 * POC: PDF/Image to 3D Polygon Extraction
 * Uses Gemini 3.1 Pro to extract lot polygons from site plans.
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { imageBase64, mimeType, lat, lng } = body;
    const geminiKey = process.env.GEMINI_API_KEY;

    if (!imageBase64 || !geminiKey) {
      return NextResponse.json({ error: "Missing image or API key" }, { status: 400 });
    }

    // b) Georeferencing validation
    if (lat !== undefined && lng !== undefined) {
      const georef = validateUSAGeoreferencing(Number(lat), Number(lng));
      if (!georef.valid) {
        return NextResponse.json(
          { error: "Georeferencing validation failed", detail: georef.error },
          { status: 422 }
        );
      }
    }

    const payloadImage = imageBase64.startsWith("data:")
      ? imageBase64.replace(/^data:[^,]+,/, "")
      : imageBase64;

    let targetImageBase64 = payloadImage;
    let pdfNative = false;
    let finalMimeType = (mimeType || "image/jpeg").includes("pdf")
      ? "image/jpeg"
      : mimeType || "image/jpeg";

    if ((mimeType || "").includes("pdf")) {
      const pages = await renderPdfToImageBase64s(payloadImage, "site-plan.pdf", 1);
      if (!pages || pages.length === 0) {
        return NextResponse.json({ error: "No PDF pages could be rasterized" }, { status: 400 });
      }
      if (pages[0].startsWith("__PDF_NATIVE__:")) {
        targetImageBase64 = pages[0].slice("__PDF_NATIVE__:".length);
        pdfNative = true;
        finalMimeType = "application/pdf";
      } else {
        targetImageBase64 = pages[0];
      }
    }

    // Extract lots
    const lotText = await callGemini(geminiKey, LOT_PROMPT, targetImageBase64, finalMimeType);
    const parsed = parseAIJson<{ lots: GeminiRawLot[] }>(lotText) || { lots: [] };
    const sourceLots = Array.isArray(parsed?.lots) ? parsed.lots : [];

    // a) Bounding-box fallback: if no lots returned, create placeholder set
    const lotFallbackCount = sourceLots.length > 0 ? sourceLots.length : 4;
    const fallbackPolygons = buildBoundingBoxFallback(lotFallbackCount);

    const lotsToProcess: GeminiRawLot[] =
      sourceLots.length > 0
        ? sourceLots
        : (["Lot 1", "Lot 2", "Lot 3", "Lot 4"].map((name) => ({ name })) as GeminiRawLot[]);

    const normalizedLots: SiteLotRecord[] = lotsToProcess
      .filter((lot) => lot && (lot.polygon || lot.name))
      .map((lot, index) => normalizeLot(lot, index, fallbackPolygons[index]));

    // c) Utility extraction with retry
    const utilityLines = await extractUtilitiesWithRetry(
      geminiKey,
      targetImageBase64,
      finalMimeType
    );

    // Suppress unused variable warning for pdfNative (used in legacy path above)
    void pdfNative;

    const payload: Vision3DExtractionResponse = {
      version: "v1",
      source: sourceLots.length > 0 ? "gemini-3.1-pro" : "fallback",
      model: "gemini-3.1-pro",
      lots: normalizedLots,
      utilityLines,
    };

    return NextResponse.json(payload);
  } catch (error) {
    console.error("[Extract3D] Error:", error);
    return NextResponse.json({ error: "Extraction failed" }, { status: 500 });
  }
}
