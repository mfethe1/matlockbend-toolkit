import { NextRequest, NextResponse } from "next/server";
import { procore } from "@/lib/connectors/procore";
import { adminDb } from "@/lib/db";

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams;
  const code = searchParams.get("code");
  const state = searchParams.get("state");
  const error = searchParams.get("error");

  if (error) {
    return NextResponse.redirect(
      new URL(`/dashboard?procore_error=${encodeURIComponent(error)}`, request.url)
    );
  }

  if (!code) {
    return NextResponse.redirect(
      new URL("/dashboard?procore_error=no_code", request.url)
    );
  }

  try {
    // Exchange authorization code for tokens
    const tokens = await procore.exchangeCode(code);

    // If we have a user session (from state param), store tokens
    if (state && adminDb) {
      try {
        const userId = state; // state = userId passed during auth initiation
        await adminDb.from("procore_connections").upsert({
          user_id: userId,
          access_token: tokens.access_token,
          refresh_token: tokens.refresh_token,
          expires_at: new Date(
            (tokens.created_at + tokens.expires_in) * 1000
          ).toISOString(),
          updated_at: new Date().toISOString(),
        });
      } catch {
        // DB save failed — still redirect with tokens in memory
        console.warn("[Procore] Failed to persist tokens to DB");
      }
    }

    return NextResponse.redirect(
      new URL("/dashboard?procore=connected", request.url)
    );
  } catch (err) {
    console.error("[Procore OAuth] Error:", err);
    return NextResponse.redirect(
      new URL(
        `/dashboard?procore_error=${encodeURIComponent(
          err instanceof Error ? err.message : "token_exchange_failed"
        )}`,
        request.url
      )
    );
  }
}
