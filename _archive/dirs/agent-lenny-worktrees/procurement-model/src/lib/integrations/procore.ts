import { IntegrationConnectorBase, TokenPayload } from "@/lib/integrations/connector-base";

export class ProcoreConnector extends IntegrationConnectorBase {
  constructor() {
    super({
      provider: "procore",
      authBaseUrl: "https://login.procore.com/oauth/authorize",
      tokenUrl: "https://api.procore.com/oauth/token",
      defaultScopes: ["read", "write"],
    });
  }

  override getAuthorizationUrl(params: { redirectUri: string; state: string; scopes?: string[]; extras?: Record<string, string> }): string {
    const clientId = this.env("PROCORE_CLIENT_ID");
    return super.getAuthorizationUrl({
      ...params,
      extras: {
        client_id: clientId,
        ...(params.extras ?? {}),
      },
    });
  }

  override async exchangeCodeForToken(code: string, redirectUri: string): Promise<TokenPayload> {
    const clientId = this.env("PROCORE_CLIENT_ID");
    const clientSecret = this.env("PROCORE_CLIENT_SECRET");

    const body = new URLSearchParams({
      grant_type: "authorization_code",
      client_id: clientId,
      client_secret: clientSecret,
      redirect_uri: redirectUri,
      code,
    });

    const token = await this.requestJson<any>(this.tokenUrl!, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });

    return {
      accessToken: token.access_token,
      refreshToken: token.refresh_token,
      expiresAt: token.expires_in ? new Date(Date.now() + token.expires_in * 1000).toISOString() : null,
      scopes: token.scope?.split(" ") ?? this.defaultScopes,
      metadata: {},
    };
  }

  override async refreshAccessToken(refreshToken: string): Promise<TokenPayload> {
    const clientId = this.env("PROCORE_CLIENT_ID");
    const clientSecret = this.env("PROCORE_CLIENT_SECRET");

    const body = new URLSearchParams({
      grant_type: "refresh_token",
      refresh_token: refreshToken,
      client_id: clientId,
      client_secret: clientSecret,
    });

    const token = await this.requestJson<any>(this.tokenUrl!, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });

    return {
      accessToken: token.access_token,
      refreshToken: token.refresh_token,
      expiresAt: token.expires_in ? new Date(Date.now() + token.expires_in * 1000).toISOString() : null,
      scopes: token.scope?.split(" ") ?? this.defaultScopes,
      metadata: {},
    };
  }

  private async procoreRequest<T>(path: string, userId: string): Promise<T> {
    const token = await this.getToken(userId);
    if (!token?.accessToken) throw new Error("Procore not connected");

    return this.requestJson<T>(`https://api.procore.com${path}`, {
      headers: {
        Authorization: `Bearer ${token.accessToken}`,
        Accept: "application/json",
      },
    });
  }

  override async performSync(userId: string): Promise<Record<string, unknown>> {
    const [projects, budgetLineItems, changeOrders, vendors, rfis, submittals] = await Promise.all([
      this.procoreRequest<any>("/rest/v1.0/projects", userId),
      this.procoreRequest<any>("/rest/v1.0/budget_line_items", userId),
      this.procoreRequest<any>("/rest/v1.0/change_orders", userId),
      this.procoreRequest<any>("/rest/v1.0/vendors", userId),
      this.procoreRequest<any>("/rest/v1.0/rfis", userId),
      this.procoreRequest<any>("/rest/v1.0/submittals", userId),
    ]);

    const result = {
      projects: projects ?? [],
      budgetLineItems: budgetLineItems ?? [],
      changeOrders: changeOrders ?? [],
      vendors: vendors ?? [],
      subcontractors: vendors ?? [],
      rfis: rfis ?? [],
      submittals: submittals ?? [],
    };

    await this.logSyncEvent(userId, "success", {
      projects: result.projects.length,
      budgetLineItems: result.budgetLineItems.length,
      changeOrders: result.changeOrders.length,
    });

    return result;
  }

  override async registerWebhook(callbackUrl: string, userId: string): Promise<Record<string, unknown>> {
    const token = await this.getToken(userId);
    if (!token?.accessToken) throw new Error("Procore not connected");

    return this.requestJson<Record<string, unknown>>(`https://api.procore.com/rest/v1.0/webhooks`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token.accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        endpoint: callbackUrl,
        events: ["project.created", "budget_line_item.updated", "change_order.updated", "rfi.updated", "submittal.updated"],
      }),
    });
  }

  override async handleWebhook(payload: unknown, _headers: Headers): Promise<Record<string, unknown>> {
    return { provider: this.provider, received: true, payload };
  }
}
