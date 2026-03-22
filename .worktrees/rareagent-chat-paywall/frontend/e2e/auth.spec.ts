import { test, expect } from '@playwright/test';

test.describe('Authentication Flow', () => {
  test.describe('Login Page', () => {
    test('should display login form', async ({ page }) => {
      await page.goto('/login');

      await expect(page).toHaveTitle(/Login|Sign In/i);
      await expect(page.getByLabel(/email/i)).toBeVisible();
      await expect(page.getByLabel(/password/i)).toBeVisible();
      await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible();
    });

    test('should show validation errors for empty form', async ({ page }) => {
      await page.goto('/login');

      await page.getByRole('button', { name: /sign in/i }).click();

      await expect(page.getByText(/email/i)).toBeVisible();
    });

    test('should show error for invalid credentials', async ({ page }) => {
      await page.goto('/login');

      await page.getByLabel(/email/i).fill('test@example.com');
      await page.getByLabel(/password/i).fill('wrongpassword');
      await page.getByRole('button', { name: /sign in/i }).click();

      // Wait for error message
      await expect(page.getByText(/invalid|incorrect/i)).toBeVisible({ timeout: 10000 });
    });

    test('should navigate to register page', async ({ page }) => {
      await page.goto('/login');

      await page.getByRole('link', { name: /sign up|register/i }).click();

      await expect(page).toHaveURL(/register/);
    });

    test('should navigate to forgot password', async ({ page }) => {
      await page.goto('/login');

      await page.getByRole('link', { name: /forgot/i }).click();

      await expect(page).toHaveURL(/forgot-password/);
    });

    test('should display SSO buttons', async ({ page }) => {
      await page.goto('/login');

      await expect(page.getByRole('button', { name: /google/i })).toBeVisible();
      await expect(page.getByRole('button', { name: /microsoft/i })).toBeVisible();
    });
  });

  test.describe('Register Page', () => {
    test('should display registration form', async ({ page }) => {
      await page.goto('/register');

      await expect(page.getByLabel(/email/i)).toBeVisible();
      await expect(page.getByLabel(/password/i)).toBeVisible();
      await expect(page.getByLabel(/name/i)).toBeVisible();
    });

    test('should show password requirements', async ({ page }) => {
      await page.goto('/register');

      await page.getByLabel(/password/i).fill('weak');

      // Should show password requirements
      await expect(page.getByText(/8 characters|uppercase|lowercase|number/i)).toBeVisible();
    });

    test('should navigate to login page', async ({ page }) => {
      await page.goto('/register');

      await page.getByRole('link', { name: /sign in|log in/i }).click();

      await expect(page).toHaveURL(/login/);
    });
  });
});

test.describe('Protected Routes', () => {
  test('should redirect unauthenticated users from dashboard', async ({ page }) => {
    await page.goto('/dashboard');

    // Should redirect to login
    await expect(page).toHaveURL(/login/);
  });

  test('should redirect unauthenticated users from billing', async ({ page }) => {
    await page.goto('/dashboard/billing');

    // Should redirect to login
    await expect(page).toHaveURL(/login/);
  });

  test('should redirect unauthenticated users from settings', async ({ page }) => {
    await page.goto('/dashboard/settings');

    // Should redirect to login
    await expect(page).toHaveURL(/login/);
  });
});
