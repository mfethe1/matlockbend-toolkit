/**
 * Blueprint Extraction Pipeline
 * Uses Claude Vision API to analyze floor plans and extract structured data.
 *
 * Research findings (AECV-bench, Feb 2026):
 * - Best LLM accuracy on floor plans: ~41% (Gemini 3.1 Pro), Claude ~35%
 * - Good at: labeled rooms (bedrooms 78%, bathrooms 74%)
 * - Weak at: doors (26%), windows (14%), small symbols
 * - Strategy: Use LLM for room identification + dimensions, then apply
 *   heuristic rules for doors/windows based on room type and area.
 *
 * Our approach: Hybrid pipeline
 * 1. Claude Vision for room ID, dimensions, and overall layout understanding
 * 2. Heuristic enrichment for element counts (doors, windows per room type)
 * 3. User review/correction step (human-in-the-loop)
 * 4. Cost database lookup for pricing
 */

import Anthropic from "@anthropic-ai/sdk"; // TODO: add to deps

export interface ExtractedRoom {
  name: string;
  type: string; // bedroom, bathroom, kitchen, living, garage, etc.
  width_ft: number;
  length_ft: number;
  area_sqft: number;
  ceiling_height_ft: number;
  doors: number;
  windows: number;
  confidence: number;
}

export interface BlueprintExtraction {
  project_type: string; // residential, commercial
  total_sqft: number;
  stories: number;
  rooms: ExtractedRoom[];
  notes: string[];
  raw_description: string;
}

const EXTRACTION_PROMPT = `You are a construction estimator analyzing a residential floor plan.

Analyze this blueprint image and extract the following structured data. Be as accurate as possible with dimensions. If you can read dimensions from the plan, use those exact values. If dimensions aren't labeled, estimate based on the scale and typical residential construction standards.

Return a JSON object with this exact structure:
{
  "project_type": "residential",
  "total_sqft": <number>,
  "stories": <number>,
  "rooms": [
    {
      "name": "<room label from plan or descriptive name>",
      "type": "<bedroom|bathroom|kitchen|living|dining|garage|laundry|closet|hallway|entry|office|other>",
      "width_ft": <number>,
      "length_ft": <number>,
      "area_sqft": <number>,
      "ceiling_height_ft": <default 9 unless noted>,
      "doors": <count visible doors>,
      "windows": <count visible windows>,
      "confidence": <0.0-1.0 how confident you are in this extraction>
    }
  ],
  "notes": ["<any important observations about the plan>"],
  "raw_description": "<brief natural language description of the home>"
}

Important:
- Count ALL rooms including closets, hallways, and utility spaces
- If a dimension is partially visible or unclear, estimate conservatively
- For open floor plans, treat connected areas as separate zones (kitchen, living, dining)
- Default ceiling height is 9ft unless the plan indicates otherwise
- Include garage if present
- Be honest about confidence — mark uncertain extractions below 0.7`;

export async function extractFromBlueprint(
  imageBase64: string,
  mediaType: "image/png" | "image/jpeg" | "image/webp" = "image/png"
): Promise<BlueprintExtraction> {
  const client = new Anthropic({
    apiKey: process.env.ANTHROPIC_API_KEY,
  });

  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 4096,
    messages: [
      {
        role: "user",
        content: [
          {
            type: "image",
            source: {
              type: "base64",
              media_type: mediaType,
              data: imageBase64,
            },
          },
          {
            type: "text",
            text: EXTRACTION_PROMPT,
          },
        ],
      },
    ],
  });

  // Parse the JSON from Claude's response
  const textContent = response.content.find((c) => c.type === "text");
  if (!textContent || textContent.type !== "text") {
    throw new Error("No text response from Claude Vision");
  }

  // Extract JSON from response (might be wrapped in markdown code blocks)
  const jsonMatch = textContent.text.match(/\{[\s\S]*\}/);
  if (!jsonMatch) {
    throw new Error("Could not parse JSON from Claude response");
  }

  const extraction: BlueprintExtraction = JSON.parse(jsonMatch[0]);

  // Apply heuristic enrichment for low-confidence element counts
  extraction.rooms = extraction.rooms.map(enrichRoomHeuristics);

  return extraction;
}

/**
 * Heuristic enrichment: supplement AI extraction with construction standards.
 * Since LLMs are weak at counting doors/windows (~26% and ~14% accuracy),
 * we apply reasonable defaults based on room type when confidence is low.
 */
function enrichRoomHeuristics(room: ExtractedRoom): ExtractedRoom {
  // Only apply heuristics if AI confidence is low
  if (room.confidence >= 0.7) return room;

  const defaults: Record<string, { doors: number; windows: number }> = {
    bedroom: { doors: 2, windows: 2 }, // entry + closet door, 2 windows typical
    bathroom: { doors: 1, windows: 1 },
    kitchen: { doors: 1, windows: 2 },
    living: { doors: 1, windows: 3 },
    dining: { doors: 1, windows: 2 },
    garage: { doors: 2, windows: 1 }, // entry + garage door
    laundry: { doors: 1, windows: 0 },
    closet: { doors: 1, windows: 0 },
    hallway: { doors: 0, windows: 0 },
    entry: { doors: 1, windows: 1 },
    office: { doors: 1, windows: 2 },
  };

  const def = defaults[room.type] || { doors: 1, windows: 1 };

  return {
    ...room,
    doors: room.doors || def.doors,
    windows: room.windows || def.windows,
  };
}
