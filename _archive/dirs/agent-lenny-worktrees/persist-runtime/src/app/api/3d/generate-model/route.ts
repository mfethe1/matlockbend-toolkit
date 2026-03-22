import { NextRequest, NextResponse } from "next/server";
import { fal } from "@fal-ai/client";
import type { LineItem } from "@/types/estimate";
import { mapLineItemToParametricPrimitive } from "@/lib/3d/parametric-primitives";
import { validate3DModelConsistency } from "@/lib/3d/qa-gate";

export const dynamic = "force-dynamic";
export const maxDuration = 120; // 3D generation can take up to 2 minutes

interface GenerateModelBody {
  prompt?: string;
  mode?: "preview" | "full";
  artStyle?: "realistic" | "sculpture";
  lineItem?: LineItem;
  runQa?: boolean;
}

/**
 * POST /api/3d/generate-model
 *
 * Generates either:
 * - Parametric primitive geometry metadata for common construction line items (preferred), or
 * - A fallback AI mesh URL from fal.ai Meshy when no primitive mapping is found.
 */
export async function POST(request: NextRequest) {
  try {
    const body = (await request.json()) as GenerateModelBody;
    const { prompt, mode = "preview", artStyle = "realistic", lineItem, runQa = false } = body;

    // Quick win #1: use dimensional parametric primitives whenever possible
    if (lineItem) {
      const primitive = mapLineItemToParametricPrimitive(lineItem);
      if (primitive) {
        const qa = runQa
          ? runQAGateNonBlocking({
              estimate: { lineItems: [lineItem] },
              model: { kind: "parametric", primitive },
            })
          : undefined;

        return NextResponse.json({
          kind: "parametric",
          primitive,
          source: "line-item-dimensions",
          mode,
          ...(qa ? { qa } : {}),
        });
      }
    }

    // Backward compatibility fallback: allow pure prompt input
    const fallbackPrompt =
      prompt ||
      lineItem?.description ||
      "construction component";

    const falKey = process.env.FAL_KEY;
    if (!falKey) {
      return NextResponse.json(
        { error: "FAL_KEY not configured" },
        { status: 500 }
      );
    }

    fal.config({ credentials: falKey });

    const enhancedPrompt = enhanceConstructionPrompt(fallbackPrompt);

    console.log(`[3D Gen] Fallback AI mesh generation: "${enhancedPrompt.slice(0, 80)}..." (mode: ${mode})`);

    const result = await fal.subscribe("fal-ai/meshy/v6-preview/text-to-3d", {
      input: {
        prompt: enhancedPrompt,
        mode,
        art_style: artStyle,
      },
      logs: true,
      onQueueUpdate: (update) => {
        if (update.status === "IN_PROGRESS" && update.logs) {
          update.logs.map((log) => log.message).forEach((msg) => {
            console.log(`[3D Gen] ${msg}`);
          });
        }
      },
    });

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const data = result.data as any;

    const aiMeshResponse = {
      kind: "ai-mesh" as const,
      modelUrl: data?.model_url || data?.model_mesh?.url || null,
      thumbnailUrl: data?.thumbnail_url || null,
      prompt: enhancedPrompt,
      mode,
    };

    const qa = runQa
      ? runQAGateNonBlocking({
          estimate: { lineItems: lineItem ? [lineItem] : [] },
          model: aiMeshResponse,
        })
      : undefined;

    return NextResponse.json({
      ...aiMeshResponse,
      ...(qa ? { qa } : {}),
    });
  } catch (err) {
    console.error("[3D Gen] Error:", err);
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "3D generation failed" },
      { status: 500 }
    );
  }
}

function runQAGateNonBlocking(payload: { estimate: { lineItems: LineItem[] }; model: unknown }) {
  try {
    const result = validate3DModelConsistency(payload);
    console.log(`[3D Gen][QA] pass=${result.pass} score=${result.score} findings=${result.findings.length}`);
    return result;
  } catch (error) {
    console.warn("[3D Gen][QA] Skipped due to runtime error:", error);
    return undefined;
  }
}

function enhanceConstructionPrompt(description: string): string {
  const desc = description.toLowerCase();

  const mappings: Array<{ match: RegExp; template: (d: string) => string }> = [
    { match: /toilet/, template: () => "A modern white porcelain toilet with tank, realistic bathroom fixture, clean white ceramic, chrome flush handle, viewed from a 3/4 angle" },
    { match: /kitchen sink/, template: () => "A stainless steel double-bowl kitchen sink with chrome faucet, undermount style, realistic kitchen fixture" },
    { match: /bathroom vanity|vanity sink/, template: () => "A bathroom vanity cabinet with white ceramic sink basin and chrome faucet, dark wood cabinet, countertop mounted" },
    { match: /bathtub|tub/, template: () => "A white acrylic bathtub, standard 5-foot alcove style, realistic bathroom fixture with chrome drain" },
    { match: /faucet/, template: () => "A chrome bathroom faucet, single handle, modern style, realistic plumbing fixture" },
    { match: /water heater/, template: () => "A 50-gallon residential water heater tank, cylindrical white/grey tank with pipes on top, realistic utility equipment" },
    { match: /outlet|receptacle/, template: () => "A standard white duplex electrical outlet with wall plate, US-style 120V receptacle, realistic electrical fixture" },
    { match: /breaker panel|electrical panel/, template: () => "A residential electrical breaker panel box, grey metal cabinet door open showing circuit breakers, realistic electrical equipment" },
    { match: /light fixture|ceiling light/, template: () => "A modern flush-mount ceiling light fixture, round white diffuser, residential lighting" },
    { match: /furnace/, template: () => "A residential gas furnace unit, grey/silver metal cabinet, realistic HVAC equipment with ductwork connections" },
    { match: /ac condenser|air conditioner/, template: () => "An outdoor AC condenser unit, grey metal housing with fan grille on top, realistic HVAC equipment" },
    { match: /ductwork|duct/, template: () => "Flexible HVAC ductwork, silver insulated flex duct, realistic mechanical equipment" },
    { match: /interior door/, template: () => "A white interior hollow-core door with chrome handle, standard 6-panel design, realistic residential door" },
    { match: /window|double.hung/, template: () => "A white vinyl double-hung window, residential style with grid pattern, realistic window unit" },
    { match: /baseboard/, template: () => "White MDF baseboard trim molding, 3.5 inch profile, realistic interior trim piece" },
    { match: /shingle|asphalt/, template: () => "Architectural asphalt roof shingles, weathered grey-brown color, realistic roofing material section" },
    { match: /metal roof/, template: () => "Standing seam metal roofing panel section, dark grey, realistic roofing material" },
    { match: /slab|foundation|concrete/, template: () => "A concrete slab section showing reinforcement mesh, grey poured concrete, realistic construction material" },
    { match: /manhole/, template: () => "A precast concrete manhole ring with iron cover/lid, circular utility access point, realistic infrastructure" },
    { match: /pvc pipe|sewer/, template: () => "Green/white PVC sewer pipe section, 8-inch diameter, realistic utility piping" },
    { match: /fire hydrant/, template: () => "A red fire hydrant, standard American style, realistic municipal infrastructure" },
  ];

  for (const { match, template } of mappings) {
    if (match.test(desc)) {
      return template(description);
    }
  }

  return `A realistic 3D model of: ${description}. Construction-grade, professional quality, realistic materials and textures, isolated on neutral background.`;
}
