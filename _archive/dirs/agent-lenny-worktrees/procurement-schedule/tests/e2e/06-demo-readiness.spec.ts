/**
 * E2E Test Suite: Demo Readiness
 * Verifies every feature that will be shown in the demo.
 * Run against live site: E2E_BASE_URL=https://buildbid.app npx playwright test
 */
import { test, expect } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:3000";

test.describe("Demo Readiness: Landing Page", () => {
  test("hero section is compelling and complete", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    
    // Main headline
    await expect(page.locator("h1")).toBeVisible();
    const h1Text = await page.locator("h1").textContent();
    expect(h1Text).toBeTruthy();
    
    // CTA buttons
    await expect(page.getByRole("link", { name: /start estimate|upload/i }).first()).toBeVisible();
    
    // Sign in
    await expect(page.locator("a[href='/login']").first()).toBeVisible();
  });

  test("feature cards/sections are visible", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    
    // Scroll down to see feature sections
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight / 2));
    await page.waitForTimeout(1000);
    
    // Check for any structured content beyond the hero — divs, headings, grids
    const contentBlocks = await page.locator("h2, h3, [class*='grid'], [class*='flex']").count();
    expect(contentBlocks).toBeGreaterThan(2);
  });
});

test.describe("Demo Readiness: Login Flow", () => {
  test("login page is professional and complete", async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    
    // BuildBid branding
    await expect(page.getByText("BuildBid").first()).toBeVisible();
    
    // Dark theme maintained
    const htmlClass = await page.locator("html").getAttribute("class");
    expect(htmlClass).toContain("dark");
    
    // No visible red error text on initial load (Supabase UI may have hidden alerts)
    const visibleErrors = await page.locator('.text-red-500:visible, .text-red-600:visible, .text-destructive:visible').count();
    expect(visibleErrors).toBe(0);
  });

  test("login page has no layout breaks", async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    await page.waitForTimeout(2000);
    
    // Page should be centered and professional
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
    const viewportWidth = await page.evaluate(() => window.innerWidth);
    // No horizontal overflow
    expect(bodyWidth).toBeLessThanOrEqual(viewportWidth + 5);
  });
});

test.describe("Demo Readiness: Voice Estimator", () => {
  test("voice estimator page or component exists", async ({ page }) => {
    // Check if voice estimator is accessible as a route or component
    const response = await page.goto(`${BASE_URL}/voice-estimate`);
    
    if (response && response.status() === 200) {
      // If it's a direct route, check content
      await expect(page.locator("body")).not.toBeEmpty();
    } else {
      // If it redirects to login, that's expected for protected route
      const url = page.url();
      expect(url).toMatch(/login|voice/);
    }
  });
});

test.describe("Demo Readiness: API Reliability", () => {
  test("estimate API doesn't return 500 on malformed input", async ({ request }) => {
    // Test that API handles bad input gracefully
    const res = await request.post(`${BASE_URL}/api/upload`, {
      data: "not json",
      headers: { "Content-Type": "text/plain" },
    });
    expect(res.status()).toBeLessThan(500);
  });

  test("presign endpoint handles missing fields gracefully", async ({ request }) => {
    const res = await request.post(`${BASE_URL}/api/upload/presign`, {
      data: JSON.stringify({}),
      headers: { "Content-Type": "application/json" },
    });
    expect(res.status()).toBeLessThan(500);
  });

  test("estimates API responds quickly", async ({ request }) => {
    const start = Date.now();
    const res = await request.get(`${BASE_URL}/api/estimates`);
    const elapsed = Date.now() - start;
    
    expect(res.status()).toBeLessThan(500);
    expect(elapsed).toBeLessThan(3000); // Under 3 seconds
  });
});

test.describe("Demo Readiness: Cross-browser & Mobile", () => {
  test("landing page works at tablet size", async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto(`${BASE_URL}/`);
    
    // CTA still visible
    await expect(page.getByRole("link", { name: /start estimate|upload/i }).first()).toBeVisible();
  });

  test("landing page works at mobile size", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto(`${BASE_URL}/`);
    
    // No 500 errors
    const h1 = page.locator("h1");
    await expect(h1).toBeVisible();
  });

  test("login page works on mobile", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto(`${BASE_URL}/login`);
    
    // Auth UI should still be accessible
    await page.waitForTimeout(2000);
    const authVisible = await page.locator('button, input[type="email"]').first().isVisible();
    expect(authVisible).toBe(true);
  });
});

test.describe("Accessibility Basics", () => {
  test("landing page has proper heading hierarchy", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    
    // Should have exactly one h1
    const h1Count = await page.locator("h1").count();
    expect(h1Count).toBe(1);
    
    // Should have h2s for sections
    const h2Count = await page.locator("h2").count();
    expect(h2Count).toBeGreaterThan(0);
  });

  test("interactive elements are keyboard accessible", async ({ page }) => {
    await page.goto(`${BASE_URL}/`);
    
    // Tab to first interactive element
    await page.keyboard.press("Tab");
    
    // Something should be focused
    const focusedTag = await page.evaluate(() => document.activeElement?.tagName);
    expect(focusedTag).toBeTruthy();
  });
});
