import { describe, expect, it, vi, beforeEach } from "vitest";
import { IntegrationConnectorBase, TokenPayload } from "@/lib/integrations/connector-base";

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(),
}));

import { createClient } from "@/utils/supabase/server";

class TestConnector extends IntegrationConnectorBase {
  constructor() {
    super({ provider: "quickbooks", authBaseUrl: "https://auth.example.com", tokenUrl: "https://token.example.com" });
  }

  exchangeCodeForToken(): Promise<TokenPayload> {
    return Promise.resolve({ accessToken: "a" });
  }
  refreshAccessToken(): Promise<TokenPayload> {
    return Promise.resolve({ accessToken: "a" });
  }
  performSync(): Promise<Record<string, unknown>> {
    return Promise.resolve({ ok: true });
  }
  registerWebhook(): Promise<Record<string, unknown>> {
    return Promise.resolve({ ok: true });
  }
  handleWebhook(): Promise<Record<string, unknown>> {
    return Promise.resolve({ ok: true });
  }

  public encryptValue(value: string) {
    return this.encrypt(value);
  }

  public decryptValue(value: string) {
    return this.decrypt(value);
  }
}

describe("IntegrationConnectorBase", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    process.env.INTEGRATION_TOKEN_ENCRYPTION_KEY = "01234567890123456789012345678901";
  });

  it("builds authorization URL with state + scope", () => {
    const connector = new TestConnector();
    const url = connector.getAuthorizationUrl({ redirectUri: "https://app/callback", state: "s1", scopes: ["a", "b"] });

    expect(url).toContain("response_type=code");
    expect(url).toContain("state=s1");
    expect(url).toContain("scope=a%20b");
  });

  it("encrypts and decrypts token values", () => {
    const connector = new TestConnector();
    const encrypted = connector.encryptValue("secret-token");
    expect(encrypted).not.toBe("secret-token");
    expect(connector.decryptValue(encrypted)).toBe("secret-token");
  });

  it("retries retryable failures", async () => {
    const connector = new TestConnector();
    const fn = vi
      .fn()
      .mockRejectedValueOnce({ status: 503 })
      .mockRejectedValueOnce({ status: 429 })
      .mockResolvedValueOnce("ok");

    const result = await connector.withRetry(fn, { retries: 3, initialDelayMs: 1 });
    expect(result).toBe("ok");
    expect(fn).toHaveBeenCalledTimes(3);
  });

  it("saves and loads encrypted tokens", async () => {
    const upsert = vi.fn().mockResolvedValue({ error: null });
    const maybeSingle = vi.fn().mockResolvedValue({
      data: {
        access_token: new TestConnector().encryptValue("access"),
        refresh_token: new TestConnector().encryptValue("refresh"),
        expires_at: null,
        scopes: ["x"],
        metadata: { a: 1 },
      },
      error: null,
    });

    const from = vi.fn((table: string) => {
      if (table === "integration_tokens") {
        return {
          upsert,
          select: vi.fn().mockReturnThis(),
          eq: vi.fn().mockReturnThis(),
          maybeSingle,
        } as any;
      }
      return {} as any;
    });

    vi.mocked(createClient).mockResolvedValue({ from } as any);

    const connector = new TestConnector();
    await connector.saveToken("u1", { accessToken: "access", refreshToken: "refresh", scopes: ["x"] });
    const token = await connector.getToken("u1");

    expect(upsert).toHaveBeenCalled();
    expect(token?.accessToken).toBe("access");
    expect(token?.refreshToken).toBe("refresh");
  });
});
