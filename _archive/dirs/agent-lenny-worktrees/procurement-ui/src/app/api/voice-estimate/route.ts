import { NextRequest, NextResponse } from "next/server";
import Anthropic from "@anthropic-ai/sdk";
import { generateEstimate } from "@/lib/estimate-engine";
import type { ExtractionResult } from "@/lib/extraction";
import { createClient } from "@/utils/supabase/server";
import { persistEstimate } from "@/lib/estimate-storage";
import type { LineItem } from "@/types/estimate";
import { v4 as uuidv4 } from "uuid";

export async function POST(request: NextRequest) {
  try {
    const supabase = await createClient();
    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser();

    if (authError || !user) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    let transcript = "";
    let location = "National Average";
    let markup = 25;
    
    const contentType = request.headers.get("content-type") || "";
    
    if (contentType.includes("application/json")) {
      // JSON body path
      const body = await request.json();
      transcript = body.text || "";
      location = body.location || location;
      markup = body.markup || markup;
    } else {
      // FormData path (multipart or urlencoded)
      const formData = await request.formData();
      const audioFile = formData.get("audio") as File | null;
      const textInput = formData.get("text") as string | null;
      location = (formData.get("location") as string) || location;
      markup = parseInt((formData.get("markup") as string) || "25", 10);
      transcript = textInput || "";

      // If audio provided, transcribe with Whisper
      if (audioFile && !transcript) {
        const openaiKey = process.env.OPENAI_API_KEY;
        if (openaiKey) {
          const whisperForm = new FormData();
          whisperForm.append("file", audioFile);
          whisperForm.append("model", "whisper-1");
          whisperForm.append("language", "en");

          const whisperRes = await fetch(
            "https://api.openai.com/v1/audio/transcriptions",
            {
              method: "POST",
              headers: { Authorization: `Bearer ${openaiKey}` },
              body: whisperForm,
            }
          );

          if (whisperRes.ok) {
            const whisperData = await whisperRes.json();
            transcript = whisperData.text;
          }
        }

        if (!transcript) {
          return NextResponse.json(
            { error: "Audio transcription not available" },
            { status: 422 }
          );
        }
      }
    }

    if (!transcript) {
      return NextResponse.json(
        { error: "No audio or text provided" },
        { status: 400 }
      );
    }

    // Parse transcript into line items using Claude
    const anthropic = new Anthropic({
      apiKey: process.env.ANTHROPIC_API_KEY!,
    });

    const parseResponse = await anthropic.messages.create({
      model: "claude-sonnet-4-6",
      max_tokens: 2048,
      messages: [
        {
          role: "user",
          content: `You are a construction estimator. Parse this spoken description into structured line items.

TRANSCRIPT: "${transcript}"

Return ONLY valid JSON:
{
  "project_name": "brief project name",
  "project_type": "residential|commercial|civil|industrial",
  "line_items": [
    {
      "description": "specific scope item with specs",
      "quantity": <number>,
      "unit": "SF|LF|CY|SY|EA|LS|TN|HR",
      "unit_price_estimate": <2025-2026 installed unit cost USD>,
      "category": "Concrete|Earthwork|Paving|Utilities|Electrical|Plumbing|HVAC|Roofing|Framing|Drywall|Flooring|Painting|Trim|Doors|Windows|Demolition|Erosion Control|Miscellaneous",
      "confidence": <50-98>,
      "source_note": "From voice description"
    }
  ],
  "warnings": ["any ambiguities or missing info"],
  "location_hint": "city/state if mentioned"
}

Use these 2025 cost benchmarks:
- Concrete flatwork 4" (3000 PSI): $8-10/SF
- Concrete flatwork 4" (4000 PSI): $9-12/SF
- Curb & gutter type B: $28-38/LF
- Asphalt paving 3"+2": $40-55/SY
- 8" PVC sewer pipe (0-8ft): $45-65/LF
- 8" PVC sewer pipe (8-12ft): $65-85/LF
- 48" manhole: $4,200-5,500/EA
- Bulk earthwork: $18-28/CY
- Erosion control silt fence: $3-5/LF
- Dewatering allowance: $8,000-25,000/LS
- Mold remediation surface: $15-25/SF
- Mold remediation full: $40-80/SF
- Drywall replacement: $4-9/SF
- Interior paint: $2-4/SF
- Hardwood flooring: $8-14/SF
- Tile flooring: $10-18/SF
- Vinyl plank: $5-9/SF

If the speaker mentions approximate measurements, calculate quantities from them.
If they say "about 200 feet of pipe" use 200.
If they mention depth for sewer, adjust pricing accordingly.`,
        },
      ],
    });

    const parseText =
      parseResponse.content[0].type === "text"
        ? parseResponse.content[0].text
        : "";
    const jsonMatch = parseText.match(/\{[\s\S]*\}/);

    if (!jsonMatch) {
      return NextResponse.json(
        { error: "Could not parse voice description", transcript },
        { status: 422 }
      );
    }

    const parsed = JSON.parse(jsonMatch[0]);

    // Build extraction result for the estimate engine
    const extraction: ExtractionResult = {
      rooms: [],
      line_items: parsed.line_items || [],
      materials_noted: [],
      overall_dimensions: "",
      specs: [],
      warnings: parsed.warnings || [],
      project_name_hint: parsed.project_name,
      document_type: "voice",
    };

    // Determine location
    const estimateLocation = parsed.location_hint || location;

    // Generate estimate (creates the shell with id, timestamps, global items)
    const estimate = generateEstimate(extraction, {
      markup,
      location: estimateLocation,
    });
    estimate.projectName = parsed.project_name || "Voice Estimate";

    // Convert Claude-parsed line items into the Estimate LineItem format
    // and inject them — generateEstimate only processes rooms, not line_items
    const voiceLineItems: LineItem[] = (parsed.line_items || []).map(
      (item: {
        description: string;
        quantity: number;
        unit: string;
        unit_price_estimate: number;
        category?: string;
        confidence?: number;
      }) => ({
        id: uuidv4(),
        category: item.category || "Miscellaneous",
        description: item.description,
        quantity: item.quantity,
        unit: item.unit,
        unitCost:
          Math.round(item.unit_price_estimate * 100) / 100,
        totalCost:
          Math.round(
            item.quantity * item.unit_price_estimate * 100
          ) / 100,
        confidence: (item.confidence || 75) / 100, // Convert 0-100 → 0-1
        source: "ai" as const,
        needsReview: true,
        reviewReason: "Voice estimate — verify quantities and pricing",
      })
    );

    // Replace engine-generated items (which are mostly empty for voice)
    // with the actual voice-parsed line items
    estimate.lineItems = voiceLineItems;

    // Recalculate totals
    const subtotal = voiceLineItems.reduce(
      (sum, item) => sum + item.totalCost,
      0
    );
    const weightedConfidence =
      subtotal > 0
        ? voiceLineItems.reduce(
            (sum, item) => sum + item.confidence * item.totalCost,
            0
          ) / subtotal
        : 0;

    estimate.subtotal = Math.round(subtotal * 100) / 100;
    estimate.total =
      Math.round(subtotal * (1 + markup / 100) * 100) / 100;
    estimate.confidence = Math.round(weightedConfidence * 100) / 100;

    const rangeSum = voiceLineItems.reduce((sum, item) => {
      const variance = (1 - item.confidence) * 0.5;
      return sum + item.totalCost * variance;
    }, 0);
    estimate.lowRange =
      Math.round((subtotal - rangeSum) * (1 + markup / 100) * 100) /
      100;
    estimate.highRange =
      Math.round((subtotal + rangeSum) * (1 + markup / 100) * 100) /
      100;

    // Persist estimate for crash-safe recovery
    try {
      await persistEstimate(estimate, user.id, {
        projectName: estimate.projectName,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      console.warn("[Voice] Save non-fatal:", msg);
    }

    console.log(
      `[Voice] Estimate ${estimate.id}: ${voiceLineItems.length} items, $${estimate.total?.toLocaleString()}`
    );

    return NextResponse.json({
      estimateId: estimate.id,
      transcript,
      projectName: parsed.project_name,
      projectType: parsed.project_type,
      total: estimate.total,
      subtotal: estimate.subtotal,
      markup,
      lineItems: estimate.lineItems.length,
      lowRange: estimate.lowRange,
      highRange: estimate.highRange,
      warnings: parsed.warnings,
      status: "complete",
    });
  } catch (error) {
    console.error("[Voice] Error:", error);
    return NextResponse.json(
      { error: "Failed to process voice estimate" },
      { status: 500 }
    );
  }
}
