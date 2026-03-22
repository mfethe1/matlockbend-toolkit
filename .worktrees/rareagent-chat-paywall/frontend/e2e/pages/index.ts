/**
 * @fileoverview Page Objects Index
 *
 * Exports all page objects for E2E tests.
 *
 * @module e2e/pages
 *
 * @example
 * import { LoginPage, PricingPage } from './pages';
 *
 * test.describe('User journey', () => {
 *   test('signs up and selects a plan', async ({ page }) => {
 *     const loginPage = new LoginPage(page);
 *     const pricingPage = new PricingPage(page);
 *
 *     await loginPage.goto();
 *     await loginPage.login('test@example.com', 'password123');
 *     await loginPage.expectSuccessfulLogin();
 *
 *     await pricingPage.goto();
 *     await pricingPage.selectPlan('Team');
 *     await pricingPage.expectCheckoutRedirect();
 *   });
 * });
 */

export { BasePage } from './base.page';
export { LoginPage } from './login.page';
export { PricingPage, type PlanName } from './pricing.page';
