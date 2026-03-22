import { test, expect } from "@playwright/test";

test.describe("Dashboard + projects navigation", () => {
  test("dashboard and projects are protected by auth", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login\?(redirectTo|next)=%2Fdashboard/);

    await page.goto("/dashboard/projects");
    await expect(page).toHaveURL(/\/login\?(redirectTo|next)=%2Fdashboard%2Fprojects/);
  });

  test("demo project cards, tabs, and links work", async ({ page }) => {
    await page.goto("/demo");

    await expect(page.getByRole("heading", { name: /creek park subdivision/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /summary/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /line items/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /breakdown/i })).toBeVisible();

    await page.getByRole("button", { name: /line items/i }).click();
    await expect(page.getByRole("columnheader", { name: /description/i })).toBeVisible();

    await page.getByRole("button", { name: /breakdown/i }).click();
    await expect(page.getByText(/project metrics/i)).toBeVisible();

    await page.getByRole("link", { name: /try with your plans/i }).click();
    await expect(page).toHaveURL(/\/login\?(redirectTo|next)=%2Fupload/);
  });
});
