import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

vi.mock("@/lib/integrations", () => ({
  isIntegrationProvider: vi.fn((p: string) => p === "quickbooks"),
  getIntegrationConnector: vi.fn(),
}));

vi.mock("@/lib/integrations/http", () => ({
  requireUser: vi.fn(),
  getIntegrationRedirectUri: vi.fn(() => "https://app.test/api/integrations/quickbooks/callback"),
  encodeOAuthState: vi.fn(() => "state-1"),
  decodeOAuthState: vi.fn(() => ({ userId: "u1", provider: "quickbooks", nonce: "n", ts: Date.now() })),
}));

import { GET as connectGET } from "@/app/api/integrations/[provider]/connect/route";
import { GET as callbackGET } from "@/app/api/integrations/[provider]/callback/route";
import { POST as syncPOST } from "@/app/api/integrations/[provider]/sync/route";
import { GET as statusGET } from "@/app/api/integrations/[provider]/status/route";
import { getIntegrationConnector } from "@/lib/integrations";
import { requireUser } from "@/lib/integrations/http";

describe("integration API routes", () => {
  const connector = {
    getAuthorizationUrl: vi.fn(() => "https://oauth.example/authorize"),
    exchangeCodeForToken: vi.fn(async () => ({ accessToken: "token" })),
    saveToken: vi.fn(async () => undefined),
    performSync: vi.fn(async () => ({ synced: true })),
    logSyncEvent: vi.fn(async () => undefined),
    healthCheck: vi.fn(async () => ({ healthy: true, details: "Connected" })),
  };

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(requireUser).mockResolvedValue({ id: "u1" } as any);
    vi.mocked(getIntegrationConnector).mockReturnValue(connector as any);
  });

  it("connect route returns authorization URL", async () => {
    const req = new NextRequest("https://app.test/api/integrations/quickbooks/connect");
    const res = await connectGET(req, { params: Promise.resolve({ provider: "quickbooks" }) });
    const json = await res.json();

    expect(res.status).toBe(200);
    expect(json.authorizationUrl).toBe("https://oauth.example/authorize");
    expect(connector.getAuthorizationUrl).toHaveBeenCalled();
  });

  it("callback exchanges code and saves token", async () => {
    const req = new NextRequest("https://app.test/api/integrations/quickbooks/callback?code=abc&state=state-1");
    const res = await callbackGET(req, { params: Promise.resolve({ provider: "quickbooks" }) });

    expect(res.status).toBe(307);
    expect(connector.exchangeCodeForToken).toHaveBeenCalledWith("abc", "https://app.test/api/integrations/quickbooks/callback");
    expect(connector.saveToken).toHaveBeenCalled();
  });

  it("sync route executes sync", async () => {
    const req = new Request("https://app.test/api/integrations/quickbooks/sync", { method: "POST" });
    const res = await syncPOST(req, { params: Promise.resolve({ provider: "quickbooks" }) });
    const json = await res.json();

    expect(res.status).toBe(200);
    expect(json.ok).toBe(true);
    expect(connector.performSync).toHaveBeenCalledWith("u1");
  });

  it("status route returns health payload", async () => {
    const req = new Request("https://app.test/api/integrations/quickbooks/status", { method: "GET" });
    const res = await statusGET(req, { params: Promise.resolve({ provider: "quickbooks" }) });
    const json = await res.json();

    expect(res.status).toBe(200);
    expect(json.status.healthy).toBe(true);
  });
});
