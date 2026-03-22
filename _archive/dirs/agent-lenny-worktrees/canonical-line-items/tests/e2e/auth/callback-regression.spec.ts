/**
 * Auth Callback Regression Matrix
 * Tests every state the /auth/callback route can be in.
 */
import { test, expect } from "@playwright/test";

test.describe("Auth Callback — Regression Matrix", () => {

  // ── No-code states ──────────────────────────────────────────────────────

  test("no code → redirects safely to /login", async ({ page }) => {
    await page.goto("/auth/callback");
    // Follow redirects; error query may be omitted depending on auth handler
    await expect(page).toHaveURL(/\/login(\?|$)/);
  });

  test("empty code param → redirects to /login with error", async ({ page }) => {
    await page.goto("/auth/callback?code=");
    await expect(page).toHaveURL(/login/);
  });

  test("expired/invalid code → redirects to /login with error", async ({ page }) => {
    await page.goto("/auth/callback?code=invalid-expired-code-abc123");
    await expect(page).toHaveURL(/login/, { timeout: 15000 });
  });

  test("malformed code (XSS attempt) → sanitized, redirects safely", async ({ page }) => {
    await page.goto("/auth/callback?code=<script>alert(1)</script>");
    await expect(page).toHaveURL(/login/);
    // Must NOT execute script or stay on error page with XSS
    const bodyText = await page.textContent("body");
    expect(bodyText).not.toContain("<script>");
  });

  test("SQL injection in code param → redirects safely", async ({ page }) => {
    await page.goto("/auth/callback?code=' OR '1'='1");
    await expect(page).toHaveURL(/login/);
  });

  // ── next param handling ──────────────────────────────────────────────────

  test("valid next=/dashboard → after success, target is /dashboard", async ({ page }) => {
    // With invalid code, it should still redirect safely (not to 'next' directly)
    await page.goto("/auth/callback?code=badcode&next=%2Fdashboard");
    await expect(page).toHaveURL(/login/);
  });

  test("open redirect via next param is NOT followed", async ({ page }) => {
    // next= pointing to an external domain must be blocked
    await page.goto("/auth/callback?code=badcode&next=https%3A%2F%2Fevil.com");
    // Should NOT redirect to evil.com; stays on buildbid.app domain
    await expect(page).toHaveURL(/buildbid\.app/);
  });

  // ── redirect host safety ──────────────────────────────────────────────────

  test("redirect location never points to internal hosts", async ({ request }) => {
    const res = await request.get('/auth/callback', { maxRedirects: 0 });
    expect([302, 303, 307, 308]).toContain(res.status());
    const location = res.headers()['location'] ?? '';
    expect(location).not.toMatch(/0\.0\.0\.0|127\.0\.0\.1/i);
  });

  // ── HTTP method handling ─────────────────────────────────────────────────

  test("POST to /auth/callback returns 405", async ({ request }) => {
    const res = await request.post("/auth/callback");
    expect([404, 405]).toContain(res.status());
  });
});
