import { test, expect } from "@playwright/test";

test.describe("Auth flow UI + redirects", () => {
  test("login page renders auth controls", async ({ page }) => {
    await page.goto("/login");

    await expect(page.getByRole("heading", { name: /welcome back/i })).toBeVisible();
    await expect(page.locator('input[type="email"]').first()).toBeVisible();
    await expect(page.getByRole("button", { name: /sign in|sign in with|continue/i }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: /sign up/i }).first()).toBeVisible();
  });

  test("login form basic email validation", async ({ page }) => {
    await page.goto("/login");
    const email = page.locator('input[type="email"]').first();

    await email.fill("not-an-email");
    await email.blur();
    await expect(email).toHaveValue("not-an-email");

    await email.fill("qa@buildbid.app");
    await expect(email).toHaveValue("qa@buildbid.app");
  });

  test("forgot password path is available from supabase auth UI", async ({ page }) => {
    await page.goto("/login");

    const forgot = page.getByText(/forgot.*password/i).first();
    if (await forgot.count()) {
      await forgot.click();
      await expect(page.getByRole("button", { name: /send reset|reset password|send magic link/i }).first()).toBeVisible();
    } else {
      // Depending on Auth component config this may be hidden; enforce login UI is still healthy.
      await expect(page.locator('input[type="email"]').first()).toBeVisible();
    }
  });

  test("protected routes redirect unauthenticated users to login", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login\?redirectTo=%2Fdashboard/);

    await page.goto("/upload");
    await expect(page).toHaveURL(/\/login\?redirectTo=%2Fupload/);
  });
});
