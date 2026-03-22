import { test, expect } from '@playwright/test';

test.describe('SSO Login Flow', () => {
  test('Google SSO login redirects to dashboard', async ({ page }) => {
    // Go to login page
    await page.goto('/login');
    
    // Mock the OAuth redirect - intercept the NextAuth Google endpoint
    await page.route('**/api/auth/signin/google**', async (route) => {
      // Simulate successful OAuth callback
      await route.fulfill({
        status: 302,
        headers: {
          'Location': '/api/auth/callback/google?code=mock-auth-code&state=mock-state',
        },
      });
    });

    // Mock the callback to simulate successful authentication
    await page.route('**/api/auth/callback/google**', async (route) => {
      // Set session cookie and redirect to dashboard
      await route.fulfill({
        status: 302,
        headers: {
          'Location': '/dashboard',
          'Set-Cookie': 'next-auth.session-token=mock-session; Path=/; HttpOnly',
        },
      });
    });

    // Click Google SSO button
    await page.getByRole('button', { name: /google/i }).click();
    
    // Should end up on dashboard
    await expect(page).toHaveURL(/dashboard/);
  });

  test('Microsoft SSO login redirects to dashboard', async ({ page }) => {
    // Go to login page
    await page.goto('/login');
    
    // Mock the OAuth redirect - intercept the NextAuth Azure AD endpoint
    await page.route('**/api/auth/signin/azure-ad**', async (route) => {
      // Simulate successful OAuth callback
      await route.fulfill({
        status: 302,
        headers: {
          'Location': '/api/auth/callback/azure-ad?code=mock-auth-code&state=mock-state',
        },
      });
    });

    // Mock the callback to simulate successful authentication
    await page.route('**/api/auth/callback/azure-ad**', async (route) => {
      // Set session cookie and redirect to dashboard
      await route.fulfill({
        status: 302,
        headers: {
          'Location': '/dashboard',
          'Set-Cookie': 'next-auth.session-token=mock-session; Path=/; HttpOnly',
        },
      });
    });

    // Click Microsoft SSO button
    await page.getByRole('button', { name: /microsoft/i }).click();
    
    // Should end up on dashboard
    await expect(page).toHaveURL(/dashboard/);
  });

  test('Session persists after page reload', async ({ page, context }) => {
    // Set up authenticated session
    await context.addCookies([
      {
        name: 'next-auth.session-token',
        value: 'mock-valid-session',
        domain: 'localhost',
        path: '/',
      },
    ]);

    // Mock session API to return authenticated user
    await page.route('**/api/auth/session**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          user: {
            name: 'Test User',
            email: 'test@example.com',
          },
          expires: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
        }),
      });
    });

    // Go to dashboard
    await page.goto('/dashboard');
    
    // Should stay on dashboard (not redirect to login)
    await expect(page).toHaveURL(/dashboard/);
    
    // Reload page
    await page.reload();
    
    // Should still be on dashboard
    await expect(page).toHaveURL(/dashboard/);
  });
});
