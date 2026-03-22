/**
 * @fileoverview Login Page Object
 *
 * Page object for the login page, encapsulating all login-related interactions.
 *
 * @module e2e/pages/login.page
 *
 * @example
 * import { LoginPage } from './pages/login.page';
 *
 * test('user can log in', async ({ page }) => {
 *   const loginPage = new LoginPage(page);
 *   await loginPage.goto();
 *   await loginPage.login('test@example.com', 'password123');
 *   await loginPage.expectSuccessfulLogin();
 * });
 */

import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './base.page';

/**
 * Login page object
 */
export class LoginPage extends BasePage {
  // Locators
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly submitButton: Locator;
  readonly googleSSOButton: Locator;
  readonly microsoftSSOButton: Locator;
  readonly forgotPasswordLink: Locator;
  readonly registerLink: Locator;
  readonly errorAlert: Locator;

  constructor(page: Page) {
    super(page);

    this.emailInput = page.getByLabel(/email/i);
    this.passwordInput = page.getByLabel(/password/i);
    this.submitButton = page.getByRole('button', { name: /sign in/i });
    this.googleSSOButton = page.getByRole('button', { name: /google/i });
    this.microsoftSSOButton = page.getByRole('button', { name: /microsoft/i });
    this.forgotPasswordLink = page.getByRole('link', { name: /forgot password/i });
    this.registerLink = page.getByRole('link', { name: /sign up|create account/i });
    this.errorAlert = page.getByRole('alert');
  }

  /**
   * Navigate to login page
   */
  async goto(): Promise<void> {
    await super.goto('/login');
  }

  /**
   * Fill login form
   */
  async fillForm(email: string, password: string): Promise<void> {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
  }

  /**
   * Submit login form
   */
  async submit(): Promise<void> {
    await this.submitButton.click();
  }

  /**
   * Login with email and password
   */
  async login(email: string, password: string): Promise<void> {
    await this.fillForm(email, password);
    await this.submit();
  }

  /**
   * Click Google SSO button
   */
  async loginWithGoogle(): Promise<void> {
    await this.googleSSOButton.click();
  }

  /**
   * Click Microsoft SSO button
   */
  async loginWithMicrosoft(): Promise<void> {
    await this.microsoftSSOButton.click();
  }

  /**
   * Click forgot password link
   */
  async clickForgotPassword(): Promise<void> {
    await this.forgotPasswordLink.click();
  }

  /**
   * Click register link
   */
  async clickRegister(): Promise<void> {
    await this.registerLink.click();
  }

  /**
   * Expect successful login (redirected to dashboard)
   */
  async expectSuccessfulLogin(): Promise<void> {
    await this.waitForUrl('/dashboard');
    await expect(this.page.getByText(/welcome|dashboard/i)).toBeVisible();
  }

  /**
   * Expect login error
   */
  async expectLoginError(message?: string | RegExp): Promise<void> {
    await expect(this.errorAlert).toBeVisible();
    if (message) {
      await expect(this.errorAlert).toContainText(message);
    }
  }

  /**
   * Expect validation error for email field
   */
  async expectEmailError(message: string | RegExp): Promise<void> {
    await expect(this.page.getByText(message)).toBeVisible();
  }

  /**
   * Expect validation error for password field
   */
  async expectPasswordError(message: string | RegExp): Promise<void> {
    await expect(this.page.getByText(message)).toBeVisible();
  }

  /**
   * Check if form is valid
   */
  async isFormValid(): Promise<boolean> {
    const emailValid = await this.emailInput.evaluate((el: HTMLInputElement) => el.validity.valid);
    const passwordValid = await this.passwordInput.evaluate((el: HTMLInputElement) => el.validity.valid);
    return emailValid && passwordValid;
  }
}
