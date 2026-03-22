import { NextResponse } from "next/server";
import { OPENAPI_SPEC } from "@/lib/agentic-discovery";

export async function GET() {
  return NextResponse.json(OPENAPI_SPEC, {
    headers: {
      "Cache-Control": "public, max-age=1200",
    },
  });
}
