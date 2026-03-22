/**
 * E2E Test Suite: Protected Route Guards
 * Verifies every protected route correctly redirects unauthenticated users.
 */
import { expect } from "@playwright/test";
import { test } from "./fixtures/auth";

const PROTECTED_ROUTES = [
  "/dashboard",
  "/upload",
  "/estimate/test-id",
  "/quote/test-id",
  "/billing",
  "/verify",
];

test.describe("Protected Route Guards (Unauthenticated)", () => {
  for (const route of PROTECTED_ROUTES) {
    test(`${route} → redirects to /login`, async ({ page }) => {
      await page.goto(route);
      await expect(page).toHaveURL(/\/login/, { timeout: 10000 });
    });
  }

  test("redirected URL includes redirectTo param", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/redirectTo=%2Fdashboard/);
  });

  test("/login with authenticated user → redirects to /dashboard", async ({ authenticatedPage }) => {
    await authenticatedPage.goto("/login");
    await expect(authenticatedPage).toHaveURL(/\/dashboard/);
  });
});
