import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

interface LineItemInput {
  description: string;
  quantity: number;
  unit: string;
  unitCost: number;
  totalCost: number;
  category?: string;
}

interface SceneObject {
  id: string;
  type: string;
  label: string;
  geometry: {
    shape: string;
    position: [number, number, number];
    dimensions: { length: number; width: number; height: number; radius?: number };
    rotation: [number, number, number];
  };
  material: { color: string; opacity: number; metalness: number };
  data: { quantity: number; unit: string; cost: number; description: string };
  connections: string[];
}

const CATEGORY_COLORS: Record<string, string> = {
  pipe: "#3b82f6",
  sewer: "#3b82f6",
  water: "#06b6d4",
  storm: "#8b5cf6",
  concrete: "#6b7280",
  manhole: "#6b7280",
  structure: "#6b7280",
  earthwork: "#92400e",
  excavation: "#92400e",
  grading: "#92400e",
  erosion: "#22c55e",
  paving: "#374151",
  asphalt: "#374151",
  general: "#f59e0b",
  mobilization: "#f59e0b",
  electrical: "#eab308",
  landscaping: "#16a34a",
  default: "#64748b",
};

function getColor(item: LineItemInput): string {
  const desc = (item.description + " " + (item.category || "")).toLowerCase();
  for (const [key, color] of Object.entries(CATEGORY_COLORS)) {
    if (desc.includes(key)) return color;
  }
  return CATEGORY_COLORS.default;
}

function getShape(item: LineItemInput): string {
  const desc = item.description.toLowerCase();
  if (desc.includes("pipe") || desc.includes("main") || desc.includes("lateral")) return "cylinder";
  if (desc.includes("manhole") || desc.includes("structure") || desc.includes("inlet")) return "cylinder";
  return "box";
}

/**
 * Deterministic 3D scene generation from line items.
 * No LLM needed — produces a reliable layout every time.
 */
function generateDeterministicScene(
  lineItems: LineItemInput[],
  projectName: string,
  projectType: string
): object {
  const sorted = [...lineItems].sort((a, b) => b.totalCost - a.totalCost);
  const totalCost = sorted.reduce((sum, i) => sum + i.totalCost, 0);

  const isPipe = projectType === "civil" || sorted.some(i =>
    i.description.toLowerCase().includes("pipe") || i.description.toLowerCase().includes("sewer")
  );

  const objects: SceneObject[] = [];
  const annotations: { text: string; position: [number, number, number]; color: string }[] = [];

  if (isPipe) {
    // Lay out pipe network: main line along X, branches at angles
    let mainX = 0;
    let objIdx = 0;

    for (const item of sorted) {
      const desc = item.description.toLowerCase();
      const color = getColor(item);
      const shape = getShape(item);

      if (desc.includes("pipe") || desc.includes("main") || desc.includes("lateral")) {
        const length = Math.min(item.quantity, 2000);
        const radius = desc.includes("15") ? 0.625 : desc.includes("12") ? 0.5 : desc.includes("8") ? 0.33 : 0.25;
        const depth = desc.includes("deep") || desc.includes("14") || desc.includes("16") ? -12 : -8;

        objects.push({
          id: `obj-${objIdx}`,
          type: "pipe",
          label: item.description.slice(0, 60),
          geometry: {
            shape: "cylinder",
            position: [mainX + length / 2, depth, 0],
            dimensions: { length, width: radius * 2, height: radius * 2, radius },
            rotation: [0, 0, Math.PI / 2],
          },
          material: { color, opacity: 0.85, metalness: 0.3 },
          data: { quantity: item.quantity, unit: item.unit, cost: item.totalCost, description: item.description },
          connections: objIdx > 0 ? [`obj-${objIdx - 1}`] : [],
        });

        mainX += length + 20;
        objIdx++;
      } else if (desc.includes("manhole") || desc.includes("structure")) {
        const count = Math.min(item.quantity, 30);
        const spacing = mainX / Math.max(count, 1);

        for (let m = 0; m < count; m++) {
          objects.push({
            id: `obj-${objIdx}`,
            type: "manhole",
            label: `${item.description.slice(0, 40)} #${m + 1}`,
            geometry: {
              shape: "cylinder",
              position: [spacing * (m + 0.5), -4, 0],
              dimensions: { length: 4, width: 4, height: 10, radius: 2 },
              rotation: [0, 0, 0],
            },
            material: { color: "#6b7280", opacity: 0.9, metalness: 0.4 },
            data: { quantity: 1, unit: "EA", cost: item.unitCost, description: item.description },
            connections: [],
          });
          objIdx++;
        }
      } else {
        // Generic material block — size proportional to cost share
        const costShare = item.totalCost / totalCost;
        const blockSize = Math.max(10, costShare * 200);

        objects.push({
          id: `obj-${objIdx}`,
          type: "material_stack",
          label: item.description.slice(0, 60),
          geometry: {
            shape: "box",
            position: [50 + (objIdx % 6) * 60, 0, 80 + Math.floor(objIdx / 6) * 50],
            dimensions: { length: blockSize, width: blockSize * 0.6, height: blockSize * 0.4 },
            rotation: [0, 0, 0],
          },
          material: { color, opacity: 0.8, metalness: 0.1 },
          data: { quantity: item.quantity, unit: item.unit, cost: item.totalCost, description: item.description },
          connections: [],
        });
        objIdx++;
      }
    }

    // Annotations
    annotations.push({
      text: `${projectName} — $${totalCost.toLocaleString()}`,
      position: [mainX / 2, 30, 0],
      color: "#60a5fa",
    });
  } else {
    // Non-pipe: grid layout of material blocks
    let col = 0;
    let row = 0;
    let objIdx = 0;

    for (const item of sorted) {
      const costShare = item.totalCost / totalCost;
      const blockSize = Math.max(15, Math.sqrt(costShare) * 150);
      const color = getColor(item);

      objects.push({
        id: `obj-${objIdx}`,
        type: "material_stack",
        label: item.description.slice(0, 60),
        geometry: {
          shape: "box",
          position: [col * 80 + 40, 0, row * 80 + 40],
          dimensions: { length: blockSize, width: blockSize * 0.7, height: blockSize * 0.5 },
          rotation: [0, 0, 0],
        },
        material: { color, opacity: 0.85, metalness: 0.15 },
        data: { quantity: item.quantity, unit: item.unit, cost: item.totalCost, description: item.description },
        connections: [],
      });

      col++;
      if (col >= 5) { col = 0; row++; }
      objIdx++;
    }
  }

  const sceneWidth = Math.max(500, ...objects.map(o => o.geometry.position[0] + 100));
  const sceneDepth = Math.max(300, ...objects.map(o => Math.abs(o.geometry.position[2]) + 100));

  return {
    scene: { width_ft: sceneWidth, depth_ft: sceneDepth, grid_spacing_ft: 50 },
    objects,
    camera: {
      position: [sceneWidth / 2, sceneWidth * 0.6, sceneDepth],
      target: [sceneWidth / 2, 0, 0],
    },
    annotations,
    metadata: {
      projectName,
      projectType,
      totalCost,
      itemCount: lineItems.length,
      objectCount: objects.length,
      generatedBy: "deterministic",
    },
  };
}

/**
 * Try to repair truncated JSON by closing open brackets/braces.
 */
function repairJSON(text: string): string {
  let cleaned = text.replace(/,\s*}/g, "}").replace(/,\s*]/g, "]");

  // Count unclosed brackets
  let braces = 0, brackets = 0;
  for (const ch of cleaned) {
    if (ch === "{") braces++;
    if (ch === "}") braces--;
    if (ch === "[") brackets++;
    if (ch === "]") brackets--;
  }

  // Close any unclosed
  while (brackets > 0) { cleaned += "]"; brackets--; }
  while (braces > 0) { cleaned += "}"; braces--; }

  return cleaned;
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { lineItems, projectType, projectName } = body;

    if (!lineItems || !Array.isArray(lineItems) || lineItems.length === 0) {
      return NextResponse.json({ error: "lineItems array required" }, { status: 400 });
    }

    // Always generate deterministic scene as fallback
    const deterministicScene = generateDeterministicScene(
      lineItems as LineItemInput[],
      projectName || "Construction Project",
      projectType || "civil"
    );

    // Try LLM enhancement if we have API key, but cap items to prevent truncation
    if (process.env.ANTHROPIC_API_KEY && lineItems.length <= 8) {
      try {
        const { default: Anthropic } = await import("@anthropic-ai/sdk");
        const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });

        const itemsList = lineItems.slice(0, 8).map((item: LineItemInput, i: number) =>
          `${i + 1}. ${item.description}: ${item.quantity} ${item.unit} @ $${item.unitCost}/unit = $${item.totalCost}`
        ).join("\n");

        const msg = await anthropic.messages.create({
          model: "claude-sonnet-4-6",
          max_tokens: 8192,
          messages: [{
            role: "user",
            content: `Generate a compact 3D scene JSON for "${projectName}" (${projectType}).
Keep it SHORT — max 10 objects. No prose, ONLY JSON.

Items: ${itemsList}

{"scene":{"width_ft":500,"depth_ft":300},"objects":[{"id":"1","type":"pipe","label":"name","geometry":{"shape":"cylinder","position":[0,0,0],"dimensions":{"length":100,"width":1,"height":1}},"material":{"color":"#3b82f6","opacity":0.9},"data":{"quantity":0,"unit":"LF","cost":0}}],"camera":{"position":[250,200,300],"target":[250,0,0]}}`
          }],
        });

        const text = msg.content[0].type === "text" ? msg.content[0].text : "";
        const jsonMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/) || text.match(/(\{[\s\S]*\})/);

        if (jsonMatch) {
          const repaired = repairJSON(jsonMatch[1]);
          const parsed = JSON.parse(repaired);
          if (parsed.objects && Array.isArray(parsed.objects) && parsed.objects.length > 0) {
            return NextResponse.json({ ...parsed, metadata: { ...((parsed as any).metadata || {}), generatedBy: "llm" } });
          }
        }
      } catch (llmError) {
        console.warn("[BOM-to-3D] LLM failed, using deterministic:", llmError);
      }
    }

    // Return deterministic scene (always works)
    return NextResponse.json(deterministicScene);
  } catch (error) {
    console.error("[BOM-to-3D] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "3D generation failed" },
      { status: 500 }
    );
  }
}
