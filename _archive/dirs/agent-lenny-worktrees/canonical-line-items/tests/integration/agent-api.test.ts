/**
 * API Contract Tests — verify all agent endpoints respond correctly
 * 
 * Tests against actual HTTP endpoints (requires `next dev` or `next start`)
 * Run with: NEXT_URL=http://localhost:3000 vitest run tests/integration/agent-api.test.ts
 * 
 * Skipped in CI when NEXT_URL is not set (no server running).
 */

import { describe, it, expect } from "vitest";

const BASE_URL = process.env.NEXT_URL;

const describeIfServer = BASE_URL ? describe : describe.skip;

describeIfServer("Agent API Contracts", () => {
  describe("POST /api/agent", () => {
    it("returns reply for simple question", async () => {
      const res = await fetch(`${BASE_URL}/api/agent`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-agent-mock": "1" },
        body: JSON.stringify({
          message: "What is a typical cost per linear foot for 8 inch PVC sewer?",
        }),
      });

      // Should succeed or 500 if no API key — but not 404
      expect([200, 500]).toContain(res.status);

      if (res.status === 200) {
        const data = await res.json();
        expect(data).toHaveProperty("reply");
        expect(typeof data.reply).toBe("string");
        expect(data.reply.length).toBeGreaterThan(0);
      }
    });

    it("rejects missing message", async () => {
      const res = await fetch(`${BASE_URL}/api/agent`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-agent-mock": "1" },
        body: JSON.stringify({}),
      });

      expect(res.status).toBe(400);
      const data = await res.json();
      expect(data.error).toContain("message required");
    });
  });

  describe("POST /api/agent/jobs", () => {
    it("enqueues a job", async () => {
      const res = await fetch(`${BASE_URL}/api/agent/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-agent-mock": "1" },
        body: JSON.stringify({
          type: "full_validation",
          estimateId: "test-123",
          input: {},
        }),
      });

      expect(res.status).toBe(200);
      const data = await res.json();
      expect(data).toHaveProperty("jobId");
      expect(data.status).toBe("pending");
    });

    it("rejects invalid job type", async () => {
      const res = await fetch(`${BASE_URL}/api/agent/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-agent-mock": "1" },
        body: JSON.stringify({ type: "nonexistent_job" }),
      });

      expect(res.status).toBe(400);
    });

    it("rejects missing type", async () => {
      const res = await fetch(`${BASE_URL}/api/agent/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-agent-mock": "1" },
        body: JSON.stringify({}),
      });

      expect(res.status).toBe(400);
    });
  });

  describe("GET /api/agent/jobs", () => {
    it("returns 400 without id param", async () => {
      const res = await fetch(`${BASE_URL}/api/agent/jobs`, {
        headers: { "x-agent-mock": "1" },
      });
      expect(res.status).toBe(400);
    });

    it("returns 404 for nonexistent job", async () => {
      const res = await fetch(`${BASE_URL}/api/agent/jobs?id=nonexistent-job-id`, {
        headers: { "x-agent-mock": "1" },
      });
      expect(res.status).toBe(404);
    });
  });

  describe("POST /api/estimate/:id (GET)", () => {
    it("returns 404 for nonexistent estimate", async () => {
      const res = await fetch(`${BASE_URL}/api/estimate/nonexistent-id-123`);
      expect(res.status).toBe(404);
    });
  });

  describe("GET /api/demo", () => {
    it("returns demo estimate data", async () => {
      const res = await fetch(`${BASE_URL}/api/demo`);
      // Demo route should exist
      expect([200]).toContain(res.status);
    });
  });
});

describeIfServer("Static Pages", () => {
  it("landing page loads", async () => {
    const res = await fetch(BASE_URL!);
    expect(res.status).toBe(200);
  });

  it("demo page loads", async () => {
    const res = await fetch(`${BASE_URL}/demo`);
    expect(res.status).toBe(200);
  });

  it("upload page loads", async () => {
    const res = await fetch(`${BASE_URL}/upload`);
    // May redirect to login
    expect([200, 307, 308]).toContain(res.status);
  });
});

describeIfServer("Agentic discovery assets", () => {
  it("serves llms.txt", async () => {
    const res = await fetch(`${BASE_URL}/llms.txt`);
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")?.includes("text/plain")).toBe(true);
    const text = await res.text();
    expect(text).toContain("BuildBid");
    expect(text).toContain("/api/agent");
  });

  it("serves llms-full.txt", async () => {
    const res = await fetch(`${BASE_URL}/llms-full.txt`);
    expect(res.status).toBe(200);
    const text = await res.text();
    expect(text).toContain("BuildBid LLMs Discovery");
    expect(text).toContain("/api/voice-estimate");
  });

  it("serves openapi.json", async () => {
    const res = await fetch(`${BASE_URL}/openapi.json`);
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")?.includes("application/json")).toBe(true);
    const body = await res.json();
    expect(body).toHaveProperty("openapi");
    expect(body).toHaveProperty("paths");
  });

  it("serves .well-known agents manifest", async () => {
    const res = await fetch(`${BASE_URL}/.well-known/agents.json`);
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")?.includes("application/json")).toBe(true);
    const body = await res.json();
    expect(body).toHaveProperty("name");
    expect(body).toHaveProperty("openapi");
    expect(Array.isArray(body?.tools)).toBe(true);
  });

  it("links are discoverable from sitemap", async () => {
    const res = await fetch(`${BASE_URL}/sitemap.xml`);
    expect(res.status).toBe(200);
    const text = await res.text();
    expect(text.includes("llms.txt")).toBe(true);
    expect(text.includes("openapi.json")).toBe(true);
    expect(text.includes("/.well-known/agents.json")).toBe(true);
  });
});
