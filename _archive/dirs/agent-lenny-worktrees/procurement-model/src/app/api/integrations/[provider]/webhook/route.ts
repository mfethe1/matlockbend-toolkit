import { NextResponse } from "next/server";
import { getIntegrationConnector, isIntegrationProvider } from "@/lib/integrations";

export async function POST(request: Request, { params }: { params: Promise<{ provider: string }> }) {
  try {
    const { provider } = await params;
    if (!isIntegrationProvider(provider)) {
      return NextResponse.json({ error: "Unsupported provider" }, { status: 400 });
    }

    const connector = getIntegrationConnector(provider);
    const payload = await request.json().catch(() => ({}));
    const result = await connector.handleWebhook(payload, request.headers);

    return NextResponse.json({ ok: true, provider, result });
  } catch (error) {
    return NextResponse.json({ error: "Webhook handling failed", details: (error as Error).message }, { status: 500 });
  }
}
