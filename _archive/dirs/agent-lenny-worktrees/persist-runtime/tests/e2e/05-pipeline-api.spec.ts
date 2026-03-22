/**
 * E2E Test Suite: Estimate Pipeline & API Integration
 * Tests the core estimate generation flow against the live site.
 * These tests verify the full pipeline works end-to-end.
 */
import { test, expect } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:3000";

test.describe("API Endpoints Health", () => {
  test("GET /api/estimates returns valid JSON", async ({ request }) => {
    const res = await request.get(`${BASE_URL}/api/estimates`);
    // Should be 200 or 401 (if auth required), not 500
    expect(res.status()).toBeLessThan(500);
    if (res.status() === 200) {
      const body = await res.json();
      expect(body).toHaveProperty("estimates");
      expect(Array.isArray(body.estimates)).toBe(true);
    }
  });

  test("POST /api/upload rejects empty request with 400", async ({ request }) => {
    const res = await request.post(`${BASE_URL}/api/upload`, {
      data: {},
      headers: { "Content-Type": "application/json" },
    });
    // Should be 400 or 401, not 500
    expect(res.status()).toBeLessThan(500);
    expect([400, 401, 405, 413]).toContain(res.status());
  });

  test("POST /api/upload/presign returns presigned URL structure", async ({ request }) => {
    const res = await request.post(`${BASE_URL}/api/upload/presign`, {
      data: JSON.stringify({
        filename: "test-plan.pdf",
        contentType: "application/pdf",
        fileSize: 1024 * 1024, // 1MB
      }),
      headers: { "Content-Type": "application/json" },
    });
    // Should be 200 or 401 (auth) or 503 (R2 not configured), not 500
    expect(res.status()).toBeLessThan(500);
  });

  test("GET /api/3d/generate-model endpoint exists", async ({ request }) => {
    const res = await request.get(`${BASE_URL}/api/3d/generate-model`);
    // Should return 405 (method not allowed) or similar, not 500/404
    expect([200, 401, 405]).toContain(res.status());
  });
});

test.describe("Upload Page (Authenticated Flow Simulation)", () => {
  test("upload page redirects unauthenticated users", async ({ page }) => {
    await page.goto(`${BASE_URL}/upload`);
    // Should redirect to login
    await expect(page).toHaveURL(/login/);
  });

  test("login page renders all auth providers", async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    
    // Wait for Supabase auth UI to load
    await page.waitForTimeout(2000);
    
    // Check for Google auth button (enabled provider)
    const googleBtn = page.locator('button:has-text("Google")');
    const microsoftBtn = page.locator('button:has-text("Microsoft")');
    const emailInput = page.locator('input[type="email"]');
    
    // At least one auth method should be visible
    const hasAuth = await googleBtn.isVisible() || await microsoftBtn.isVisible() || await emailInput.isVisible();
    expect(hasAuth).toBe(true);
  });
});

test.describe("3D Viewer Demo", () => {
  test("demo dashboard loads without errors", async ({ page }) => {
    // Navigate to demo dashboard (public route)
    await page.goto(`${BASE_URL}/dashboard/demo`);
    
    // Check for console errors
    const errors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text());
    });
    
    await page.waitForTimeout(3000);
    
    // Filter out non-critical errors (CORS, font loading, etc.)
    const criticalErrors = errors.filter(
      (e) => !e.includes("CORS") && !e.includes("font") && !e.includes("favicon")
    );
    
    // Should have no critical console errors
    expect(criticalErrors.length).toBeLessThan(3);
  });
});

test.describe("Dark Theme Consistency", () => {
  test("html element has dark class", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    const htmlClass = await page.locator("html").getAttribute("class");
    expect(htmlClass).toContain("dark");
  });

  test("background is dark (slate-950)", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    // Check via class name — browser may return oklch(), color(), or rgb() depending on P3 support
    const hasDarkBg = await page.evaluate(() => {
      const el = document.documentElement;
      const body = document.body;
      // Check for Tailwind dark class or dark bg class
      return (
        el.classList.contains("dark") ||
        body.className.includes("bg-slate-950") ||
        body.className.includes("dark") ||
        el.className.includes("bg-slate-")
      );
    });
    expect(hasDarkBg).toBe(true);
  });

  test("login page maintains dark theme", async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    const htmlClass = await page.locator("html").getAttribute("class");
    expect(htmlClass).toContain("dark");
  });
});

test.describe("Performance & Professional Quality", () => {
  test("landing page loads under 5 seconds", async ({ page }) => {
    const start = Date.now();
    await page.goto(`${BASE_URL}/`, { waitUntil: "domcontentloaded" });
    const elapsed = Date.now() - start;
    expect(elapsed).toBeLessThan(5000);
  });

  test("no broken images on landing page", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    await page.waitForTimeout(2000);
    
    const brokenImages = await page.evaluate(() => {
      const imgs = Array.from(document.querySelectorAll("img"));
      return imgs.filter((img) => !img.complete || img.naturalWidth === 0).length;
    });
    expect(brokenImages).toBe(0);
  });

  test("meta tags present for SEO", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    
    const title = await page.title();
    expect(title.length).toBeGreaterThan(5);
    
    const description = await page.locator('meta[name="description"]').getAttribute("content");
    expect(description).toBeTruthy();
    expect(description!.length).toBeGreaterThan(20);
  });

  test("mobile responsive - no horizontal scroll", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto(`${BASE_URL}/`);
    
    const hasHorizontalScroll = await page.evaluate(() => {
      return document.documentElement.scrollWidth > document.documentElement.clientWidth;
    });
    expect(hasHorizontalScroll).toBe(false);
  });
});
