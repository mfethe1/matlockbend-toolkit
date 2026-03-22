import { NextRequest, NextResponse } from "next/server";
import { decodeOAuthState, getIntegrationRedirectUri } from "@/lib/integrations/http";
import { getIntegrationConnector, isIntegrationProvider } from "@/lib/integrations";

type OAuthState = { userId: string; provider: string; nonce: string; ts: number };

const STATE_MAX_AGE_MS = 10 * 60 * 1000; // 10 minutes

export async function GET(request: NextRequest, { params }: { params: Promise<{ provider: string }> }) {
  try {
    const { provider } = await params;
    if (!isIntegrationProvider(provider)) {
      return NextResponse.json({ error: "Unsupported provider" }, { status: 400 });
    }

    const state = request.nextUrl.searchParams.get("state");
    const code = request.nextUrl.searchParams.get("code");
    const errorParam = request.nextUrl.searchParams.get("error");

    if (errorParam) {
      const errorDesc = request.nextUrl.searchParams.get("error_description") ?? errorParam;
      return NextResponse.redirect(
        new URL(`/dashboard/integrations?error=${encodeURIComponent(errorDesc)}`, request.nextUrl.origin)
      );
    }

    if (!state || !code) {
      return NextResponse.json({ error: "Missing OAuth state or code" }, { status: 400 });
    }

    const parsed = decodeOAuthState<OAuthState>(state);
    if (parsed.provider !== provider) {
      return NextResponse.json({ error: "Invalid OAuth state" }, { status: 400 });
    }

    // Guard against stale/replayed state tokens
    if (Date.now() - parsed.ts > STATE_MAX_AGE_MS) {
      return NextResponse.redirect(
        new URL("/dashboard/integrations?error=OAuth+session+expired", request.nextUrl.origin)
      );
    }

    const connector = getIntegrationConnector(provider);
    const redirectUri = getIntegrationRedirectUri(request, provider);

    // QBO sends realmId as a query param on the callback — capture it
    const realmId = request.nextUrl.searchParams.get("realmId");

    const token = await connector.exchangeCodeForToken(code, redirectUri);

    // Merge realmId from callback query param into token metadata
    if (provider === "quickbooks" && realmId) {
      token.metadata = { ...token.metadata, realmId };
    }

    await connector.saveToken(parsed.userId, token);

    return NextResponse.redirect(new URL("/dashboard/integrations?connected=" + provider, request.nextUrl.origin));
  } catch (error) {
    console.error(`[OAuth callback] ${(error as Error).message}`);
    return NextResponse.redirect(
      new URL(`/dashboard/integrations?error=${encodeURIComponent((error as Error).message)}`, request.nextUrl.origin)
    );
  }
}
