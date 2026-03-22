import crypto from "node:crypto";
import { createClient } from "@/utils/supabase/server";

export type IntegrationProvider = "quickbooks" | "planswift" | "bluebeam" | "procore";

export type TokenPayload = {
  accessToken: string;
  refreshToken?: string;
  expiresAt?: string | null;
  scopes?: string[];
  metadata?: Record<string, unknown>;
};

export type IntegrationTokenRow = {
  id?: string;
  user_id: string;
  provider: IntegrationProvider;
  access_token: string;
  refresh_token: string | null;
  expires_at: string | null;
  scopes: string[] | null;
  metadata: Record<string, unknown> | null;
  created_at?: string;
  updated_at?: string;
};

export type ConnectorHealth = {
  healthy: boolean;
  details?: string;
  tokenExpiresAt?: string | null;
  lastSyncAt?: string | null;
};

export type RateLimitConfig = {
  retries: number;
  initialDelayMs: number;
  retryableStatusCodes: number[];
};

export abstract class IntegrationConnectorBase {
  readonly provider: IntegrationProvider;
  readonly authBaseUrl: string;
  readonly tokenUrl?: string;
  readonly defaultScopes: string[];
  readonly rateLimit: RateLimitConfig;

  protected constructor(params: {
    provider: IntegrationProvider;
    authBaseUrl: string;
    tokenUrl?: string;
    defaultScopes?: string[];
    rateLimit?: Partial<RateLimitConfig>;
  }) {
    this.provider = params.provider;
    this.authBaseUrl = params.authBaseUrl;
    this.tokenUrl = params.tokenUrl;
    this.defaultScopes = params.defaultScopes ?? [];
    this.rateLimit = {
      retries: params.rateLimit?.retries ?? 3,
      initialDelayMs: params.rateLimit?.initialDelayMs ?? 300,
      retryableStatusCodes: params.rateLimit?.retryableStatusCodes ?? [408, 425, 429, 500, 502, 503, 504],
    };
  }

  abstract exchangeCodeForToken(code: string, redirectUri: string): Promise<TokenPayload>;
  abstract refreshAccessToken(refreshToken: string): Promise<TokenPayload>;
  abstract performSync(userId: string): Promise<Record<string, unknown>>;
  abstract registerWebhook(callbackUrl: string, userId: string): Promise<Record<string, unknown>>;
  abstract handleWebhook(payload: unknown, headers: Headers): Promise<Record<string, unknown>>;

  getAuthorizationUrl(params: { redirectUri: string; state: string; scopes?: string[]; extras?: Record<string, string> }): string {
    const scope = encodeURIComponent((params.scopes ?? this.defaultScopes).join(" "));
    const redirectUri = encodeURIComponent(params.redirectUri);
    const state = encodeURIComponent(params.state);
    const extras = params.extras
      ? "&" +
        Object.entries(params.extras)
          .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
          .join("&")
      : "";

    return `${this.authBaseUrl}?response_type=code&redirect_uri=${redirectUri}&scope=${scope}&state=${state}${extras}`;
  }

  async withRetry<T>(fn: () => Promise<T>, config?: Partial<RateLimitConfig>): Promise<T> {
    const cfg: RateLimitConfig = {
      retries: config?.retries ?? this.rateLimit.retries,
      initialDelayMs: config?.initialDelayMs ?? this.rateLimit.initialDelayMs,
      retryableStatusCodes: config?.retryableStatusCodes ?? this.rateLimit.retryableStatusCodes,
    };

    let attempt = 0;
    let delay = cfg.initialDelayMs;

    while (true) {
      try {
        return await fn();
      } catch (error) {
        const status = this.extractStatusCode(error);
        const shouldRetry = attempt < cfg.retries && (status === undefined || cfg.retryableStatusCodes.includes(status));
        if (!shouldRetry) throw error;

        await this.sleep(delay);
        attempt += 1;
        delay = delay * 2;
      }
    }
  }

  async saveToken(userId: string, payload: TokenPayload): Promise<void> {
    const supabase = await createClient();

    const encryptedAccess = this.encrypt(payload.accessToken);
    const encryptedRefresh = payload.refreshToken ? this.encrypt(payload.refreshToken) : null;

    const { error } = await supabase.from("integration_tokens").upsert(
      {
        user_id: userId,
        provider: this.provider,
        access_token: encryptedAccess,
        refresh_token: encryptedRefresh,
        expires_at: payload.expiresAt ?? null,
        scopes: payload.scopes ?? this.defaultScopes,
        metadata: payload.metadata ?? {},
      } satisfies IntegrationTokenRow,
      { onConflict: "user_id,provider" }
    );

    if (error) throw new Error(`Failed to save token for ${this.provider}: ${error.message}`);
  }

  async getToken(userId: string): Promise<TokenPayload | null> {
    const supabase = await createClient();
    const { data, error } = await supabase
      .from("integration_tokens")
      .select("access_token,refresh_token,expires_at,scopes,metadata")
      .eq("user_id", userId)
      .eq("provider", this.provider)
      .maybeSingle();

    if (error) throw new Error(`Failed to load token for ${this.provider}: ${error.message}`);
    if (!data) return null;

    return {
      accessToken: this.decrypt(data.access_token),
      refreshToken: data.refresh_token ? this.decrypt(data.refresh_token) : undefined,
      expiresAt: data.expires_at,
      scopes: data.scopes ?? [],
      metadata: (data.metadata ?? {}) as Record<string, unknown>,
    };
  }

  async disconnect(userId: string): Promise<void> {
    const supabase = await createClient();
    const { error } = await supabase.from("integration_tokens").delete().eq("user_id", userId).eq("provider", this.provider);
    if (error) throw new Error(`Failed to disconnect ${this.provider}: ${error.message}`);
  }

  async logSyncEvent(userId: string, status: "success" | "error", details?: Record<string, unknown>, errorText?: string): Promise<void> {
    const supabase = await createClient();
    const { error } = await supabase.from("integration_sync_log").insert({
      user_id: userId,
      provider: this.provider,
      status,
      details: details ?? {},
      error_text: errorText ?? null,
    });
    if (error) throw new Error(`Failed to write sync log for ${this.provider}: ${error.message}`);
  }

  async healthCheck(userId: string): Promise<ConnectorHealth> {
    const supabase = await createClient();
    const token = await this.getToken(userId);

    if (!token) return { healthy: false, details: "Not connected", tokenExpiresAt: null, lastSyncAt: null };

    const { data } = await supabase
      .from("integration_sync_log")
      .select("created_at,status")
      .eq("user_id", userId)
      .eq("provider", this.provider)
      .order("created_at", { ascending: false })
      .limit(1)
      .maybeSingle();

    const expiresSoon = token.expiresAt ? new Date(token.expiresAt).getTime() < Date.now() + 5 * 60_000 : false;

    return {
      healthy: !expiresSoon,
      details: expiresSoon ? "Token expires soon" : "Connected",
      tokenExpiresAt: token.expiresAt ?? null,
      lastSyncAt: data?.created_at ?? null,
    };
  }

  protected async requestJson<T>(url: string, init: RequestInit): Promise<T> {
    const response = await this.withRetry(() => fetch(url, init));
    if (!response.ok) {
      throw new Error(`${this.provider} request failed (${response.status}): ${await response.text()}`);
    }
    return (await response.json()) as T;
  }

  protected env(name: string): string {
    const value = process.env[name];
    if (!value) throw new Error(`Missing required environment variable: ${name}`);
    return value;
  }

  protected encrypt(plainText: string): string {
    const key = this.getEncryptionKey();
    const iv = crypto.randomBytes(12);
    const cipher = crypto.createCipheriv("aes-256-gcm", key, iv);
    const encrypted = Buffer.concat([cipher.update(plainText, "utf8"), cipher.final()]);
    const authTag = cipher.getAuthTag();
    return Buffer.concat([iv, authTag, encrypted]).toString("base64");
  }

  protected decrypt(cipherText: string): string {
    const key = this.getEncryptionKey();
    const payload = Buffer.from(cipherText, "base64");
    const iv = payload.subarray(0, 12);
    const authTag = payload.subarray(12, 28);
    const encrypted = payload.subarray(28);

    const decipher = crypto.createDecipheriv("aes-256-gcm", key, iv);
    decipher.setAuthTag(authTag);
    const decrypted = Buffer.concat([decipher.update(encrypted), decipher.final()]);
    return decrypted.toString("utf8");
  }

  protected getEncryptionKey(): Buffer {
    const raw = process.env.INTEGRATION_TOKEN_ENCRYPTION_KEY;
    if (!raw) {
      throw new Error("Missing required environment variable: INTEGRATION_TOKEN_ENCRYPTION_KEY");
    }

    if (/^[A-Za-z0-9+/=]+$/.test(raw)) {
      const parsed = Buffer.from(raw, "base64");
      if (parsed.length === 32) return parsed;
    }

    if (raw.length === 64 && /^[a-fA-F0-9]+$/.test(raw)) {
      const parsed = Buffer.from(raw, "hex");
      if (parsed.length === 32) return parsed;
    }

    return crypto.createHash("sha256").update(raw).digest();
  }

  private sleep(ms: number) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  private extractStatusCode(error: unknown): number | undefined {
    if (typeof error !== "object" || !error) return undefined;
    const anyError = error as { status?: number; response?: { status?: number } };
    return anyError.status ?? anyError.response?.status;
  }
}
