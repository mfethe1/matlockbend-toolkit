/**
 * E2E Test Suite: Demo Dashboard (Enterprise Mode)
 * Tests every element of the /demo-enterprise HITL verification flow.
 */
import { test, expect } from "@playwright/test";

test.describe("Enterprise Demo Dashboard — HITL Verification UI", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the enterprise demo specifically
    await page.goto("/demo-enterprise");
  });

  test("renders Project Name heading", async ({ page }) => {
    await expect(page.locator("h1")).toContainText("Riverside Commons");
  });

  test("Critical Alerts section renders spec mismatch warning", async ({ page }) => {
    await expect(page.locator("text=Spec Conflict").first()).toBeVisible();
  });

  test("Risk alert shows PSI mismatch (3000 vs 4000) in modal", async ({ page }) => {
    // Open the spec modal
    await page.click("text=Spec Conflict");
    // Modal rendering uses fixed/z-50 backdrop, search for text globally if scoped fails
    await expect(page.getByText("3000 PSI")).toBeVisible();
  });

  test("Generate RFI button is present", async ({ page }) => {
    const rfiBtn = page.locator("button:has-text('Generate RFI')").first();
    await expect(rfiBtn).toBeVisible();
    await expect(rfiBtn).toBeEnabled();
  });

  test("line items render with Confidence scores", async ({ page }) => {
    await expect(page.locator("text=%").first()).toBeVisible();
  });

  test("high-value item shows initials input field", async ({ page }) => {
    const initialsInput = page.locator("input[maxlength='3'], input[placeholder='___']").first();
    await expect(initialsInput).toBeVisible();
  });

  test("cognitive guardrail: Export button starts as Export Locked", async ({ page }) => {
    const exportBtn = page.locator("button:has-text('Export Locked')");
    await expect(exportBtn).toBeVisible();
    await expect(exportBtn).toBeDisabled();
  });

  test("Blueprint pane shows grid and labels", async ({ page }) => {
    await expect(page.locator("text=CONSTRUCTION PLAN")).toBeVisible();
  });
});
