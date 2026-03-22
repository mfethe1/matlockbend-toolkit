import { NextResponse } from "next/server";
import { AGENTS_MANIFEST } from "@/lib/agentic-discovery";

export async function GET() {
  return NextResponse.json(AGENTS_MANIFEST, {
    headers: {
      "Cache-Control": "public, max-age=1200",
    },
  });
}
