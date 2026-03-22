import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

/**
 * POST /api/vision/render
 * 
 * Generates a photorealistic render of a construction site using Gemini 3.1 Pro
 * or falls back to DALL-E. Takes a description or site data and produces
 * a rendered image of what the final project will look like.
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { description, projectName, lineItems, style } = body;

    if (!description && !lineItems) {
      return NextResponse.json({ error: "Provide description or lineItems" }, { status: 400 });
    }

    // Build render prompt
    const renderStyle = style || "aerial_photo";
    let prompt = "";

    if (lineItems && Array.isArray(lineItems)) {
      const itemSummary = lineItems.slice(0, 15).map((item: any) =>
        `${item.description} (${item.quantity} ${item.unit})`
      ).join(", ");

      prompt = `Create a photorealistic ${renderStyle === "aerial_photo" ? "aerial drone photograph" : "professional architectural rendering"} of a construction site for "${projectName || "Construction Project"}". 

The project includes: ${itemSummary}.

Show the construction site at the stage where earthwork and utilities installation is underway. Include realistic details like:
- Orange construction fencing
- Equipment (excavators, dump trucks)
- Open trenches with pipe being installed
- Stacked materials on pallets
- Porta-potties and job trailer
- Survey stakes and grade markers
- Realistic sky and surrounding terrain
Make it look like a real construction job site photo.`;
    } else {
      prompt = description;
    }

    // Try Gemini first (nano banana style), fall back to DALL-E
    const geminiKey = process.env.GEMINI_API_KEY;
    const openaiKey = process.env.OPENAI_API_KEY;

    let imageData: { base64: string; mimeType: string } | null = null;

    if (geminiKey) {
      try {
        // Use Gemini 3.1 Pro (latest available with image output)
        const geminiRes = await fetch(
          `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-pro:generateContent?key=${geminiKey}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              contents: [{ parts: [{ text: prompt }] }],
              generationConfig: {
                responseModalities: ["IMAGE", "TEXT"],
              },
            }),
          }
        );

        if (geminiRes.ok) {
          const geminiData = await geminiRes.json();
          const parts = geminiData?.candidates?.[0]?.content?.parts || [];
          for (const part of parts) {
            if (part.inlineData) {
              imageData = {
                base64: part.inlineData.data,
                mimeType: part.inlineData.mimeType || "image/png",
              };
              break;
            }
          }
        }
      } catch (e) {
        console.warn("[Render] Gemini flash failed, trying Gemini 3 Pro:", e);
      }
    }

    // Try Gemini 3 Pro Image (highest quality)
    if (!imageData && geminiKey) {
      try {
        const gemini3Res = await fetch(
          `https://generativelanguage.googleapis.com/v1beta/models/gemini-3-pro-image-preview:generateContent?key=${geminiKey}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              contents: [{ parts: [{ text: prompt }] }],
              generationConfig: {
                responseModalities: ["IMAGE", "TEXT"],
              },
            }),
          }
        );

        if (gemini3Res.ok) {
          const gemini3Data = await gemini3Res.json();
          const parts3 = gemini3Data?.candidates?.[0]?.content?.parts || [];
          for (const part of parts3) {
            if (part.inlineData) {
              imageData = {
                base64: part.inlineData.data,
                mimeType: part.inlineData.mimeType || "image/png",
              };
              break;
            }
          }
        }
      } catch (e) {
        console.warn("[Render] Gemini 3 Pro also failed:", e);
      }
    }

    // Fallback to DALL-E
    if (!imageData && openaiKey) {
      try {
        const dalleRes = await fetch("https://api.openai.com/v1/images/generations", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${openaiKey}`,
          },
          body: JSON.stringify({
            model: "dall-e-3",
            prompt: prompt.slice(0, 4000),
            n: 1,
            size: "1792x1024",
            quality: "hd",
            response_format: "b64_json",
          }),
        });

        if (dalleRes.ok) {
          const dalleData = await dalleRes.json();
          if (dalleData.data?.[0]?.b64_json) {
            imageData = {
              base64: dalleData.data[0].b64_json,
              mimeType: "image/png",
            };
          }
        }
      } catch (e) {
        console.warn("[Render] DALL-E failed:", e);
      }
    }

    if (!imageData) {
      return NextResponse.json({ error: "Image generation failed — no API available" }, { status: 500 });
    }

    return NextResponse.json({
      image: `data:${imageData.mimeType};base64,${imageData.base64}`,
      prompt: prompt.slice(0, 200),
      model: geminiKey ? "gemini-3.1" : "dall-e-3",
    });
  } catch (error) {
    console.error("[Render] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Render failed" },
      { status: 500 }
    );
  }
}
