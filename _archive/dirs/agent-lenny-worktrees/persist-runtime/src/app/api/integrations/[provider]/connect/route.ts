import crypto from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { getIntegrationConnector, isIntegrationProvider } from "@/lib/integrations";
import { encodeOAuthState, getIntegrationRedirectUri, requireUser } from "@/lib/integrations/http";

export async function GET(request: NextRequest, { params }: { params: Promise<{ provider: string }> }) {
  try {
    const { provider } = await params;
    if (!isIntegrationProvider(provider)) {
      return NextResponse.json({ error: "Unsupported provider" }, { status: 400 });
    }

    const user = await requireUser();
    const connector = getIntegrationConnector(provider);
    const redirectUri = getIntegrationRedirectUri(request, provider);

    const state = encodeOAuthState({
      userId: user.id,
      provider,
      nonce: crypto.randomUUID(),
      ts: Date.now(),
    });

    const url = connector.getAuthorizationUrl({
      redirectUri,
      state,
      extras: provider === "procore" ? { response_type: "code" } : undefined,
    });

    return NextResponse.json({ provider, authorizationUrl: url, state });
  } catch (error) {
    if (error instanceof Error && error.message === "UNAUTHORIZED") {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    return NextResponse.json({ error: "Failed to initiate OAuth", details: (error as Error).message }, { status: 500 });
  }
}
