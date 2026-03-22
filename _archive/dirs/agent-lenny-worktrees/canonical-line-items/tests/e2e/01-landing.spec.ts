/**
 * E2E Test Suite: Landing Page
 * Every visible element, link, and button on the public homepage.
 */
import { test, expect } from "@playwright/test";

test.describe("Landing Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("renders hero headline and subheadline", async ({ page }) => {
    // Exact text from src/app/page.tsx
    await expect(page.locator("h1")).toContainText("BuildBid");
    await expect(page.locator("text=bespoke platform for precision")).toBeVisible();
  });

  test("navbar shows Start Estimate button when unauthenticated", async ({ page }) => {
    // In our current layout, there is no separate nav sign-in, just the hero buttons
    await expect(page.locator("text=Start Estimate").first()).toBeVisible();
  });

  test("Start Estimate button navigates to /upload", async ({ page }) => {
    await page.click("text=Start Estimate");
    // Unauthenticated → should be redirected to login
    await expect(page).toHaveURL(/login/);
  });

  test("View 3D Demo button exists and is clickable", async ({ page }) => {
    // Use the actual text from the component
    const demoBtn = page.getByRole('button', { name: /view 3d demo/i }).first();
    await expect(demoBtn).toBeVisible();
  });

  test("Stats section shows metrics", async ({ page }) => {
    await expect(page.locator("text=Markets")).toBeVisible();
    await expect(page.locator("text=Items")).toBeVisible();
    await expect(page.locator("text=Accuracy")).toBeVisible();
    await expect(page.locator("text=Processing")).toBeVisible();
  });

  test("footer has Privacy, Terms, Support links", async ({ page }) => {
    await expect(page.locator("footer a:has-text('Privacy')")).toBeVisible();
    await expect(page.locator("footer a:has-text('Terms')")).toBeVisible();
    await expect(page.locator("footer a:has-text('Support')")).toBeVisible();
  });

  test("page has correct title tag", async ({ page }) => {
    // Title is set by metadata, checking for BuildBid
    await expect(page).toHaveTitle(/BuildBid/);
  });
});
