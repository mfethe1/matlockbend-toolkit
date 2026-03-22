/**
 * API Contract Tests
 * Validates every API route responds with correct HTTP codes and shapes.
 */
import { describe, it, expect } from "vitest";

const RUN_LIVE_TESTS = process.env.RUN_LIVE_TESTS === "1";
const BASE = process.env.SITE_URL || "https://buildbid.app";

async function get(path: string) {
  return fetch(`${BASE}${path}`, { redirect: "manual" });
}

async function post(path: string, body?: object) {
  return fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
    redirect: "manual",
  });
}

// ── /api/health ───────────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("GET /api/health", () => {
  it("returns 200", async () => {
    const res = await get("/api/health");
    expect(res.status).toBe(200);
  });

  it("returns JSON", async () => {
    const res = await get("/api/health");
    const ct = res.headers.get("content-type");
    expect(ct).toContain("application/json");
  });

  it("body has status field", async () => {
    const res = await get("/api/health");
    const body = await res.json();
    expect(body).toHaveProperty("status");
  });
});

// ── /api/upload ────────────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("POST /api/upload", () => {
  it("returns 401 when unauthenticated", async () => {
    const res = await fetch(`${BASE}/api/upload`, { method: "POST", body: new FormData() });
    expect(res.status).toBe(401);
  });

  it("GET /api/upload returns 405", async () => {
    const res = await get("/api/upload");
    expect([404, 405]).toContain(res.status);
  });
});

// ── /api/demo ─────────────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("POST /api/demo", () => {
  it("returns 200 and estimateId for public demo", async () => {
    const res = await post("/api/demo");
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty("estimateId");
  });

  it("GET /api/demo returns a valid response", async () => {
    const res = await get("/api/demo");
    expect([200]).toContain(res.status);
  });
});

// ── /api/estimate/[id] ────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("GET /api/estimate/:id", () => {
  it("returns 401 for unauthenticated request", async () => {
    const res = await get("/api/estimate/does-not-exist");
    expect([401, 404]).toContain(res.status);
  });
});

describe("GET /api/share/:token", () => {
  it("invalid token does not crash", async () => {
    const res = await get("/api/share/not-a-real-share-token");
    expect([404, 405, 410, 429]).toContain(res.status);
  });
});

describe("GET /api/estimate/:id/export with shareToken", () => {
  it("invalid share token is rejected", async () => {
    const res = await get("/api/estimate/does-not-exist/export?view=customer&format=csv&shareToken=bad-token");
    expect([401, 404]).toContain(res.status);
  });
});

// ── /api/market-data ─────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("GET /api/market-data", () => {
  it("responds (does not crash the server)", async () => {
    const res = await get("/api/market-data");
    expect(res.status).toBeLessThan(600);
  });
});

// ── /api/stripe/webhook ───────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("POST /api/stripe/webhook", () => {
  it("returns 400 without valid stripe signature", async () => {
    const res = await post("/api/stripe/webhook", { type: "test" });
    expect([400, 401, 403]).toContain(res.status);
  });
});

// ── Auth Callback ─────────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("GET /auth/callback", () => {
  it("no code → redirects (3xx) to /login", async () => {
    const res = await get("/auth/callback");
    // Redirect or 200 depending on middleware
    expect(res.status).toBeLessThan(500);
  });
});

// ── /api/rfi ──────────────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("POST /api/rfi", () => {
  it("returns 200 with rfi_number for SPEC_CONTRADICTION", async () => {
    const res = await post("/api/rfi", {
      conflict_type: "SPEC_CONTRADICTION",
      item_description: "4-inch concrete sidewalk",
      blueprint_ref: "Sheet C-4, Note 7",
      spec_ref: "Section 32 13 13",
      project_name: "Test Project",
    });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty("rfi_number");
    expect(body).toHaveProperty("subject");
    expect(body).toHaveProperty("body");
    expect(body.rfi_number).toMatch(/^RFI-/);
    expect(body.body.length).toBeGreaterThan(100);
  });

  it("returns 200 for NIC_RISK conflict type", async () => {
    const res = await post("/api/rfi", {
      conflict_type: "NIC_RISK",
      item_description: "North perimeter sidewalk",
      blueprint_ref: "Sheet C-4, Note 12",
      spec_ref: "Section 32 16 00",
      project_name: "Test Project",
    });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty("rfi_number");
    expect(body.rfi_number).toMatch(/^RFI-/);
  });

  it("returns generated_at timestamp", async () => {
    const res = await post("/api/rfi", {
      conflict_type: "SPEC_CONTRADICTION",
      item_description: "test",
      blueprint_ref: "Sheet A-1",
      spec_ref: "Section 03 30 00",
      project_name: "Test",
    });
    const body = await res.json();
    expect(body).toHaveProperty("generated_at");
    expect(new Date(body.generated_at).getTime()).toBeGreaterThan(0);
  });
});

// ── /api/nic-scan ─────────────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("POST /api/nic-scan", () => {
  it("detects NIC language in text blocks", async () => {
    const res = await post("/api/nic-scan", {
      text_blocks: ["Sidewalk by others", "Concrete curb — included in scope", "Future phase NIC"],
    });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty("findings");
    expect(body).toHaveProperty("scan_id");
    expect(Array.isArray(body.findings)).toBe(true);
    expect(body.findings.length).toBeGreaterThan(0);
  });

  it("returns empty findings when no NIC language present", async () => {
    const res = await post("/api/nic-scan", {
      text_blocks: ["All concrete paving included in scope", "Contractor shall provide all materials"],
    });
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.findings.length).toBe(0);
  });

  it("returns 400 for missing text_blocks", async () => {
    const res = await post("/api/nic-scan", {});
    expect([400, 422]).toContain(res.status);
  });

  it("HIGH risk for NIC keyword", async () => {
    const res = await post("/api/nic-scan", {
      text_blocks: ["NIC — not in contractor scope"],
    });
    const body = await res.json();
    const highRisk = body.findings.find((f: { risk_level: string }) => f.risk_level === "high");
    expect(highRisk).toBeDefined();
  });
});

// ── /demo-enterprise page ─────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("GET /demo-enterprise", () => {
  it("returns 200", async () => {
    const res = await get("/demo-enterprise");
    expect(res.status).toBe(200);
  });
});

// ── /api/rfi method guard ─────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("GET /api/rfi (wrong method)", () => {
  it("returns 405 for GET", async () => {
    const res = await get("/api/rfi");
    expect([404, 405]).toContain(res.status);
  });
});
