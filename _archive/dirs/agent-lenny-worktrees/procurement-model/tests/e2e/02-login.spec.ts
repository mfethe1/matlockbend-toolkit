/**
 * E2E Test Suite: Login UI
 */
import { test, expect } from "@playwright/test";

test.describe("Login Page — UI & Validation", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/login");
  });

  test("renders BuildBid brand link", async ({ page }) => {
    // Keep this resilient to icon/text tweaks (e.g., "B BuildBid" vs "BuildBid")
    const brandLink = page
      .locator('a[href="/"]')
      .filter({ hasText: /buildbid/i })
      .first();
    await expect(brandLink).toBeVisible();
  });

  test("shows Welcome Back heading", async ({ page }) => {
    await expect(page.locator("h1")).toContainText("Welcome Back");
  });

  test("email input accepts valid email", async ({ page }) => {
    // Supabase Auth UI uses standard email input
    const emailInput = page.locator('input[type="email"]');
    await emailInput.fill("demo@buildbid.app");
    await expect(emailInput).toHaveValue("demo@buildbid.app");
  });

  test("Professional footer message", async ({ page }) => {
    await expect(page.getByText(/Protected by BuildBid Enterprise Security/i)).toBeVisible();
  });
});
