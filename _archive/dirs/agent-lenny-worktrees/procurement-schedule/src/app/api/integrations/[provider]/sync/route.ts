import { NextResponse } from "next/server";
import { getIntegrationConnector, isIntegrationProvider } from "@/lib/integrations";
import { requireUser } from "@/lib/integrations/http";

export async function POST(_request: Request, { params }: { params: Promise<{ provider: string }> }) {
  try {
    const { provider } = await params;
    if (!isIntegrationProvider(provider)) {
      return NextResponse.json({ error: "Unsupported provider" }, { status: 400 });
    }

    const user = await requireUser();
    const connector = getIntegrationConnector(provider);

    try {
      const data = await connector.performSync(user.id);
      await connector.logSyncEvent(user.id, "success", { syncedAt: new Date().toISOString() });
      return NextResponse.json({ ok: true, provider, data });
    } catch (error) {
      await connector.logSyncEvent(user.id, "error", undefined, (error as Error).message);
      return NextResponse.json({ ok: false, provider, error: (error as Error).message }, { status: 500 });
    }
  } catch (error) {
    if (error instanceof Error && error.message === "UNAUTHORIZED") {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    return NextResponse.json({ error: "Sync failed", details: (error as Error).message }, { status: 500 });
  }
}
