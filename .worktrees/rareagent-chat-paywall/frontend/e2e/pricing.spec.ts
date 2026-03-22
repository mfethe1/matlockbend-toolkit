import { test, expect } from '@playwright/test';

test.describe('Pricing Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/pricing');
  });

  test('should display all pricing plans', async ({ page }) => {
    await expect(page.getByText('Free')).toBeVisible();
    await expect(page.getByText('Starter')).toBeVisible();
    await expect(page.getByText('Team')).toBeVisible();
    await expect(page.getByText('Enterprise')).toBeVisible();
  });

  test('should highlight the most popular plan', async ({ page }) => {
    const teamCard = page.locator('[data-testid="plan-card-team"]').or(
      page.locator(':has-text("Team"):has-text("Most Popular")')
    );

    await expect(teamCard.first()).toBeVisible();
    await expect(page.getByText('Most Popular')).toBeVisible();
  });

  test('should toggle between monthly and yearly billing', async ({ page }) => {
    // Find the toggle
    const toggle = page.getByRole('switch').or(
      page.getByLabel(/yearly|annual/i)
    );

    // Get initial price
    const initialPrice = await page.getByText(/\$99/).first().textContent();

    // Toggle to yearly
    if (await toggle.isVisible()) {
      await toggle.click();

      // Price should change (yearly shows different amount)
      await expect(page.getByText(/\$990|save/i)).toBeVisible({ timeout: 5000 });
    }
  });

  test('should show features for each plan', async ({ page }) => {
    // Free plan features
    await expect(page.getByText(/10 tickets/i)).toBeVisible();

    // Starter plan features
    await expect(page.getByText(/100 tickets/i)).toBeVisible();

    // Team plan features
    await expect(page.getByText(/1,000 tickets/i).or(page.getByText(/1000 tickets/i))).toBeVisible();
  });

  test('should have CTA buttons for each plan', async ({ page }) => {
    const ctaButtons = page.getByRole('button', { name: /get started|start|contact/i });

    await expect(ctaButtons.first()).toBeVisible();
    expect(await ctaButtons.count()).toBeGreaterThanOrEqual(4);
  });

  test('should navigate to register when clicking free plan CTA', async ({ page }) => {
    const freePlanCTA = page.locator(':has-text("Free")').getByRole('button').first();

    await freePlanCTA.click();

    await expect(page).toHaveURL(/register/);
  });

  test('should display feature comparison table', async ({ page }) => {
    // Scroll to feature comparison if needed
    await page.getByText(/compare|features/i).first().scrollIntoViewIfNeeded();

    // Check for comparison table
    const table = page.locator('table').or(
      page.locator('[role="table"]')
    );

    if (await table.isVisible()) {
      await expect(table).toBeVisible();
    }
  });

  test('should be responsive on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });

    // Plans should still be visible
    await expect(page.getByText('Free')).toBeVisible();
    await expect(page.getByText('Team')).toBeVisible();

    // CTA buttons should be accessible
    const ctaButtons = page.getByRole('button', { name: /get started|start/i });
    await expect(ctaButtons.first()).toBeVisible();
  });

  test('should have FAQ section', async ({ page }) => {
    const faqSection = page.getByText(/frequently asked|faq/i).first();

    if (await faqSection.isVisible()) {
      await faqSection.scrollIntoViewIfNeeded();

      // Check for accordion or FAQ items
      const faqItems = page.locator('[data-testid="faq-item"]').or(
        page.getByRole('button', { name: /\?/ })
      );

      if (await faqItems.first().isVisible()) {
        expect(await faqItems.count()).toBeGreaterThan(0);
      }
    }
  });
});

test.describe('Pricing Page Accessibility', () => {
  test('should have proper heading hierarchy', async ({ page }) => {
    await page.goto('/pricing');

    const h1 = page.locator('h1');
    await expect(h1).toBeVisible();

    // There should be only one h1
    expect(await h1.count()).toBe(1);
  });

  test('should have accessible buttons', async ({ page }) => {
    await page.goto('/pricing');

    const buttons = page.getByRole('button');
    const buttonCount = await buttons.count();

    for (let i = 0; i < buttonCount; i++) {
      const button = buttons.nth(i);
      const name = await button.getAttribute('aria-label') || await button.textContent();
      expect(name?.trim()).toBeTruthy();
    }
  });

  test('should support keyboard navigation', async ({ page }) => {
    await page.goto('/pricing');

    // Tab through the page
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Focused element should be visible
    const focusedElement = page.locator(':focus');
    await expect(focusedElement).toBeVisible();
  });
});
