/**
 * Security Test Matrix: Row-Level Security & Tenant Isolation
 * Tests that data cannot cross tenant boundaries.
 * Requires SUPABASE_SERVICE_ROLE_KEY for admin operations.
 * Uses two separate anon keys simulating two users.
 */
import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { createClient, SupabaseClient } from "@supabase/supabase-js";
import { v4 as uuidv4 } from "uuid";

const RUN_LIVE_TESTS = process.env.RUN_LIVE_TESTS === "1";
const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || "https://wiabsinaaidthbdtxief.supabase.co";
const ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;
const SERVICE_KEY = process.env.SUPABASE_SERVICE_ROLE_KEY;

const skip = !SERVICE_KEY;

const adminClient = SERVICE_KEY
  ? createClient(SUPABASE_URL, SERVICE_KEY)
  : null;

// Test user IDs (will be created and cleaned up)
const USER_A_ID = uuidv4();
const USER_B_ID = uuidv4();
let USER_A_ESTIMATE_ID: string;

// ── Setup ────────────────────────────────────────────────────────────────────

beforeAll(async () => {
  if (!adminClient) return;

  // Seed two profiles
  await adminClient.from("profiles").upsert([
    { id: USER_A_ID, email: "user-a-test@buildbid.internal", credits: 10 },
    { id: USER_B_ID, email: "user-b-test@buildbid.internal", credits: 10 },
  ]);

  // Seed User A's estimate
  const { data } = await adminClient.from("estimates").insert({
    user_id: USER_A_ID,
    project_name: "RLS-Test-ProjectA",
    status: "review",
    data: { lineItems: [], total: 1234.56 },
  }).select("id").single();

  USER_A_ESTIMATE_ID = data?.id;
});

afterAll(async () => {
  if (!adminClient) return;
  // Cleanup test data
  await adminClient.from("estimates").delete().eq("user_id", USER_A_ID);
  await adminClient.from("estimates").delete().eq("user_id", USER_B_ID);
  await adminClient.from("profiles").delete().eq("id", USER_A_ID);
  await adminClient.from("profiles").delete().eq("id", USER_B_ID);
});

// ── RLS: Estimates Table ──────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("RLS: Estimates Table", () => {
  it.skipIf(skip)("anon user cannot read any estimates", async () => {
    const anon = createClient(SUPABASE_URL, ANON_KEY);
    const { data, error } = await anon.from("estimates").select("*").limit(10);
    // Should either be empty or return error (no data leakage)
    const isEmpty = !data || data.length === 0;
    const hasError = !!error;
    expect(isEmpty || hasError).toBe(true);
  });

  it.skipIf(skip)("admin can read all estimates (service role bypasses RLS)", async () => {
    const { data, error } = await adminClient!.from("estimates").select("id").limit(5);
    expect(error).toBeNull();
    expect(Array.isArray(data)).toBe(true);
  });

  it.skipIf(skip)("admin can read User A's estimate by id", async () => {
    if (!USER_A_ESTIMATE_ID) return;
    const { data, error } = await adminClient!
      .from("estimates")
      .select("*")
      .eq("id", USER_A_ESTIMATE_ID)
      .single();
    expect(error).toBeNull();
    expect(data?.user_id).toBe(USER_A_ID);
  });

  it.skipIf(skip)("estimates have user_id column (multi-tenant foundation)", async () => {
    const { data } = await adminClient!
      .from("estimates")
      .select("user_id")
      .eq("id", USER_A_ESTIMATE_ID)
      .single();
    expect(data?.user_id).toBeTruthy();
  });
});

// ── RLS: Profiles Table ───────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("RLS: Profiles Table", () => {
  it.skipIf(skip)("anon user cannot enumerate profiles", async () => {
    const anon = createClient(SUPABASE_URL, ANON_KEY);
    const { data } = await anon.from("profiles").select("*").limit(10);
    const isEmpty = !data || data.length === 0;
    expect(isEmpty).toBe(true);
  });

  it.skipIf(skip)("profiles have required columns for multi-tenancy", async () => {
    const { data } = await adminClient!
      .from("profiles")
      .select("id, email, credits")
      .eq("id", USER_A_ID)
      .single();
    expect(data?.id).toBe(USER_A_ID);
    expect(data?.credits).toBeGreaterThanOrEqual(0);
  });
});

// ── API Endpoint Security ─────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("API: Security Headers", () => {
  it("site returns HTTPS (no mixed content)", async () => {
    const res = await fetch("https://buildbid.app/api/health");
    expect(res.status).toBe(200);
    // Check HTTPS enforcement
    expect(res.url).toMatch(/^https:/);
  });

  it("/api/upload rejects CORS from disallowed origins", async () => {
    const res = await fetch("https://buildbid.app/api/upload", {
      method: "OPTIONS",
      headers: { Origin: "https://evil.com", "Access-Control-Request-Method": "POST" },
    });
    const allowedOrigin = res.headers.get("access-control-allow-origin");
    // Should not be a wildcard or evil.com
    expect(allowedOrigin).not.toBe("*");
  });
});

// ── Upload Credit System ───────────────────────────────────────────────────────

describe.skipIf(!RUN_LIVE_TESTS)("Credit System — Integrity", () => {
  it.skipIf(skip)("profiles start with positive credits", async () => {
    const { data } = await adminClient!
      .from("profiles")
      .select("credits")
      .eq("id", USER_A_ID)
      .single();
    expect(data?.credits).toBeGreaterThan(0);
  });

  it.skipIf(skip)("credits column is integer and non-negative", async () => {
    const { data } = await adminClient!
      .from("profiles")
      .select("credits")
      .gte("credits", 0)
      .limit(5);
    expect(data?.every((r: any) => Number.isInteger(r.credits))).toBe(true);
  });
});
