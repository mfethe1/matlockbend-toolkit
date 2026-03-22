import { IntegrationConnectorBase, TokenPayload } from "@/lib/integrations/connector-base";

export class BluebeamConnector extends IntegrationConnectorBase {
  override getAuthorizationUrl(params: { redirectUri: string; state: string; scopes?: string[]; extras?: Record<string, string> }): string {
    const clientId = this.env("BLUEBEAM_CLIENT_ID");
    return super.getAuthorizationUrl({
      ...params,
      extras: { client_id: clientId, ...(params.extras ?? {}) },
    });
  }

  constructor() {
    super({
      provider: "bluebeam",
      authBaseUrl: "https://oauth.bluebeam.com/authorize",
      tokenUrl: "https://oauth.bluebeam.com/token",
      defaultScopes: ["studio:read", "studio:write", "markups:read"],
    });
  }

  override async exchangeCodeForToken(code: string, redirectUri: string): Promise<TokenPayload> {
    const clientId = this.env("BLUEBEAM_CLIENT_ID");
    const clientSecret = this.env("BLUEBEAM_CLIENT_SECRET");

    const body = new URLSearchParams({
      grant_type: "authorization_code",
      code,
      redirect_uri: redirectUri,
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

  override async refreshAccessToken(refreshToken: string): Promise<TokenPayload> {
    const clientId = this.env("BLUEBEAM_CLIENT_ID");
    const clientSecret = this.env("BLUEBEAM_CLIENT_SECRET");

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

  private async bluebeamRequest<T>(path: string, userId: string): Promise<T> {
    const token = await this.getToken(userId);
    if (!token) throw new Error("Bluebeam not connected");

    return this.requestJson<T>(`https://api.bluebeam.com${path}`, {
      headers: {
        Authorization: `Bearer ${token.accessToken}`,
        Accept: "application/json",
      },
    });
  }

  override async performSync(userId: string): Promise<Record<string, unknown>> {
    const [sessions, documents, markups, measurements] = await Promise.all([
      this.bluebeamRequest<any>("/v1/studio/sessions", userId),
      this.bluebeamRequest<any>("/v1/studio/documents", userId),
      this.bluebeamRequest<any>("/v1/markups", userId),
      this.bluebeamRequest<any>("/v1/measurements", userId),
    ]);

    const takeoffQuantities = (measurements?.data ?? []).map((m: any) => ({
      measurementId: m.id,
      subject: m.subject,
      quantity: m.quantity,
      unit: m.unit,
      page: m.page,
    }));

    const result = {
      sessions: sessions?.data ?? [],
      documents: documents?.data ?? [],
      markups: markups?.data ?? [],
      measurements: measurements?.data ?? [],
      takeoffQuantities,
    };

    await this.logSyncEvent(userId, "success", {
      sessions: result.sessions.length,
      documents: result.documents.length,
      measurements: takeoffQuantities.length,
    });

    return result;
  }

  override async registerWebhook(callbackUrl: string, userId: string): Promise<Record<string, unknown>> {
    const token = await this.getToken(userId);
    if (!token) throw new Error("Bluebeam not connected");

    return this.requestJson<Record<string, unknown>>(`https://api.bluebeam.com/v1/webhooks`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token.accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ callback_url: callbackUrl, events: ["session.updated", "markup.created", "measurement.updated"] }),
    });
  }

  override async handleWebhook(payload: unknown, _headers: Headers): Promise<Record<string, unknown>> {
    return { provider: this.provider, received: true, payload };
  }
}
