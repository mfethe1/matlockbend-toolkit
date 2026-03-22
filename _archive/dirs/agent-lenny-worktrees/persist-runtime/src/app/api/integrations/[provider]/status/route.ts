import { NextResponse } from "next/server";
import { getIntegrationConnector, integrationProviders, isIntegrationProvider } from "@/lib/integrations";
import { requireUser } from "@/lib/integrations/http";

export async function GET(_request: Request, { params }: { params: Promise<{ provider: string }> }) {
  try {
    const { provider } = await params;
    const user = await requireUser();

    if (provider === "all") {
      const statuses = await Promise.all(
        integrationProviders.map(async (item) => ({ provider: item, status: await getIntegrationConnector(item).healthCheck(user.id) }))
      );
      return NextResponse.json({ statuses });
    }

    if (!isIntegrationProvider(provider)) {
      return NextResponse.json({ error: "Unsupported provider" }, { status: 400 });
    }

    const connector = getIntegrationConnector(provider);
    const status = await connector.healthCheck(user.id);
    return NextResponse.json({ provider, status });
  } catch (error) {
    if (error instanceof Error && error.message === "UNAUTHORIZED") {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    return NextResponse.json({ error: "Status check failed", details: (error as Error).message }, { status: 500 });
  }
}

export async function DELETE(_request: Request, { params }: { params: Promise<{ provider: string }> }) {
  try {
    const { provider } = await params;
    if (!isIntegrationProvider(provider)) {
      return NextResponse.json({ error: "Unsupported provider" }, { status: 400 });
    }

    const user = await requireUser();
    const connector = getIntegrationConnector(provider);
    await connector.disconnect(user.id);

    return NextResponse.json({ ok: true, provider, disconnected: true });
  } catch (error) {
    if (error instanceof Error && error.message === "UNAUTHORIZED") {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    return NextResponse.json({ error: "Disconnect failed", details: (error as Error).message }, { status: 500 });
  }
}
