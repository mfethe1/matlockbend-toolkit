import { IntegrationConnectorBase, TokenPayload } from "@/lib/integrations/connector-base";

export class PlanSwiftConnector extends IntegrationConnectorBase {
  constructor() {
    super({
      provider: "planswift",
      authBaseUrl: "https://api.planswift.com/oauth/authorize",
      tokenUrl: "https://api.planswift.com/oauth/token",
      defaultScopes: ["takeoffs:read", "takeoffs:write", "estimates:write"],
    });
  }

  override async exchangeCodeForToken(code: string, redirectUri: string): Promise<TokenPayload> {
    const apiKey = this.env("PLANSWIFT_API_KEY");
    return {
      accessToken: apiKey,
      refreshToken: undefined,
      expiresAt: null,
      scopes: this.defaultScopes,
      metadata: { codeUsed: Boolean(code), redirectUri },
    };
  }

  override async refreshAccessToken(): Promise<TokenPayload> {
    const apiKey = this.env("PLANSWIFT_API_KEY");
    return { accessToken: apiKey, expiresAt: null, scopes: this.defaultScopes, metadata: {} };
  }

  private async planswiftRequest<T>(path: string, userId: string, init?: RequestInit): Promise<T> {
    const token = await this.getToken(userId);
    const accessToken = token?.accessToken ?? this.env("PLANSWIFT_API_KEY");
    return this.requestJson<T>(`https://api.planswift.com${path}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
  }

  override async performSync(userId: string): Promise<Record<string, unknown>> {
    const [takeoffs, estimates] = await Promise.all([
      this.planswiftRequest<any>("/v1/takeoffs", userId),
      this.planswiftRequest<any>("/v1/estimates", userId),
    ]);

    const quantityMapping = (takeoffs?.data ?? []).map((takeoff: any) => ({
      takeoffId: takeoff.id,
      itemCode: takeoff.item_code,
      quantity: takeoff.quantity,
      unit: takeoff.unit,
    }));

    const estimateLineItems = (estimates?.data ?? []).flatMap((estimate: any) =>
      (estimate.line_items ?? []).map((line: any) => ({
        estimateId: estimate.id,
        lineItemId: line.id,
        itemCode: line.item_code,
        quantity: line.quantity,
        unitCost: line.unit_cost,
      }))
    );

    const result = {
      takeoffData: takeoffs?.data ?? [],
      estimates: estimates?.data ?? [],
      estimateLineItems,
      quantityMapping,
    };

    await this.logSyncEvent(userId, "success", {
      takeoffs: result.takeoffData.length,
      estimateLineItems: estimateLineItems.length,
    });

    return result;
  }

  override async registerWebhook(callbackUrl: string): Promise<Record<string, unknown>> {
    return {
      provider: this.provider,
      registered: true,
      callbackUrl,
      note: "PlanSwift webhook registration recorded; configure remote callback in PlanSwift admin if required.",
    };
  }

  override async handleWebhook(payload: unknown, _headers: Headers): Promise<Record<string, unknown>> {
    return {
      provider: this.provider,
      received: true,
      payload,
      eventType: (payload as any)?.event ?? "unknown",
    };
  }
}
