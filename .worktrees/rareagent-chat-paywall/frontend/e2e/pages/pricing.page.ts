/**
 * @fileoverview Pricing Page Object
 *
 * Page object for the pricing page, encapsulating all pricing-related interactions.
 *
 * @module e2e/pages/pricing.page
 *
 * @example
 * import { PricingPage } from './pages/pricing.page';
 *
 * test('user can select a plan', async ({ page }) => {
 *   const pricingPage = new PricingPage(page);
 *   await pricingPage.goto();
 *   await pricingPage.selectPlan('Team');
 *   await pricingPage.expectCheckoutRedirect();
 * });
 */

import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './base.page';

/**
 * Plan names
 */
export type PlanName = 'Free' | 'Starter' | 'Team' | 'Enterprise';

/**
 * Pricing page object
 */
export class PricingPage extends BasePage {
  // Locators
  readonly billingToggle: Locator;
  readonly monthlyLabel: Locator;
  readonly yearlyLabel: Locator;
  readonly faqSection: Locator;

  constructor(page: Page) {
    super(page);

    this.billingToggle = page.getByRole('switch');
    this.monthlyLabel = page.getByText(/monthly/i);
    this.yearlyLabel = page.getByText(/yearly|annual/i);
    this.faqSection = page.getByRole('region', { name: /faq|frequently asked/i });
  }

  /**
   * Navigate to pricing page
   */
  async goto(): Promise<void> {
    await super.goto('/pricing');
  }

  /**
   * Get plan card by name
   */
  getPlanCard(planName: PlanName): Locator {
    return this.page.locator(`[data-plan="${planName.toLowerCase()}"]`).or(
      this.page.getByRole('article').filter({ hasText: planName })
    );
  }

  /**
   * Get plan select button
   */
  getPlanSelectButton(planName: PlanName): Locator {
    const card = this.getPlanCard(planName);
    return card.getByRole('button', { name: /select|get started|start free|contact/i });
  }

  /**
   * Select a plan
   */
  async selectPlan(planName: PlanName): Promise<void> {
    await this.getPlanSelectButton(planName).click();
  }

  /**
   * Toggle to yearly billing
   */
  async selectYearlyBilling(): Promise<void> {
    await this.billingToggle.check();
  }

  /**
   * Toggle to monthly billing
   */
  async selectMonthlyBilling(): Promise<void> {
    await this.billingToggle.uncheck();
  }

  /**
   * Get displayed price for a plan
   */
  async getPlanPrice(planName: PlanName): Promise<string> {
    const card = this.getPlanCard(planName);
    const priceElement = card.locator('[data-price]').or(card.getByText(/\$\d+/));
    const text = await priceElement.textContent();
    return text ?? '';
  }

  /**
   * Check if plan card shows "Popular" badge
   */
  async isPlanPopular(planName: PlanName): Promise<boolean> {
    const card = this.getPlanCard(planName);
    const badge = card.getByText(/popular|recommended/i);
    return badge.isVisible();
  }

  /**
   * Get plan features
   */
  async getPlanFeatures(planName: PlanName): Promise<string[]> {
    const card = this.getPlanCard(planName);
    const features = await card.locator('li').allTextContents();
    return features;
  }

  /**
   * Expand FAQ section by question
   */
  async expandFaq(question: string | RegExp): Promise<void> {
    await this.faqSection.getByRole('button', { name: question }).click();
  }

  /**
   * Get FAQ answer
   */
  async getFaqAnswer(question: string | RegExp): Promise<string> {
    await this.expandFaq(question);
    const panel = this.faqSection.getByRole('region');
    return (await panel.textContent()) ?? '';
  }

  /**
   * Expect checkout redirect (for paid plans)
   */
  async expectCheckoutRedirect(): Promise<void> {
    await this.waitForUrl(/checkout|stripe|register/);
  }

  /**
   * Expect contact form or modal (for enterprise)
   */
  async expectContactForm(): Promise<void> {
    await expect(
      this.page.getByRole('dialog').or(this.page.getByText(/contact sales|get in touch/i))
    ).toBeVisible();
  }

  /**
   * Expect plan to be highlighted as current
   */
  async expectCurrentPlan(planName: PlanName): Promise<void> {
    const card = this.getPlanCard(planName);
    await expect(card.getByText(/current plan/i)).toBeVisible();
  }

  /**
   * Verify all plans are displayed
   */
  async expectAllPlansVisible(): Promise<void> {
    const plans: PlanName[] = ['Free', 'Starter', 'Team', 'Enterprise'];
    for (const plan of plans) {
      await expect(this.getPlanCard(plan)).toBeVisible();
    }
  }

  /**
   * Verify pricing toggle works correctly
   */
  async verifyPricingToggle(): Promise<void> {
    // Get monthly price
    await this.selectMonthlyBilling();
    const monthlyPrice = await this.getPlanPrice('Team');

    // Get yearly price
    await this.selectYearlyBilling();
    const yearlyPrice = await this.getPlanPrice('Team');

    // Yearly should show a different (discounted) price
    expect(yearlyPrice).not.toBe(monthlyPrice);
  }
}
