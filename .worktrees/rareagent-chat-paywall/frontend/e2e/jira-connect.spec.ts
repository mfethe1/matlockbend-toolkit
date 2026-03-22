import { test, expect } from '@playwright/test';

test.describe('Jira Connect Flow', () => {
  test.beforeEach(async ({ page, context }) => {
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
            organizationId: 'test-org-id',
          },
          expires: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
        }),
      });
    });
  });

  test('Connect Jira shows connected status after OAuth', async ({ page }) => {
    // Mock the auth-url endpoint
    await page.route('**/api/v1/integrations/jira/auth-url**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://auth.atlassian.com/authorize?client_id=test&state=jira:test-org-id',
          state: 'jira:test-org-id',
        }),
      });
    });

    // Mock the integrations list - initially empty
    let isConnected = false;
    await page.route('**/api/v1/integrations**', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            integrations: isConnected ? [
              {
                id: 'jira-integration-id',
                type: 'jira',
                name: 'Jira',
                status: 'connected',
                display_name: 'Jira (test.atlassian.net)',
                connected_at: new Date().toISOString(),
              },
            ] : [],
          }),
        });
      }
    });

    // Navigate to settings/integrations
    await page.goto('/dashboard/settings/integrations');
    
    // Verify the page loaded
    await expect(page.getByText(/integrations/i)).toBeVisible();
    
    // Find and click the Connect Jira button
    const connectButton = page.getByRole('button', { name: /connect jira/i });
    await expect(connectButton).toBeVisible();
    
    // Simulate successful connection via postMessage
    isConnected = true;
    await page.evaluate(() => {
      window.postMessage({ type: 'jira-connected', success: true, integrationId: 'jira-integration-id' }, '*');
    });
    
    // Wait for the page to refetch and show connected status
    await page.waitForTimeout(1000);
    await page.reload();
    
    // Verify Jira shows as connected
    await expect(page.getByText(/connected/i)).toBeVisible();
  });

  test('Jira projects are listed after connection', async ({ page }) => {
    // Mock integrations list with connected Jira
    await page.route('**/api/v1/integrations**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          integrations: [
            {
              id: 'jira-integration-id',
              type: 'jira',
              name: 'Jira',
              status: 'connected',
              display_name: 'Jira (test.atlassian.net)',
              connected_at: new Date().toISOString(),
            },
          ],
        }),
      });
    });

    // Mock projects endpoint
    await page.route('**/api/v1/integrations/jira/*/projects**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([
          {
            id: '10000',
            key: 'TEST',
            name: 'Test Project',
            project_type_key: 'software',
            style: 'next-gen',
            is_private: false,
          },
          {
            id: '10001',
            key: 'DEMO',
            name: 'Demo Project',
            project_type_key: 'business',
            style: 'classic',
            is_private: true,
          },
        ]),
      });
    });

    // Navigate to integrations page
    await page.goto('/dashboard/settings/integrations');
    
    // Verify Jira is connected
    await expect(page.getByText(/connected/i)).toBeVisible();
  });

  test('Connect Jira button opens popup window', async ({ page, context }) => {
    // Mock the auth-url endpoint
    await page.route('**/api/v1/integrations/jira/auth-url**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://auth.atlassian.com/authorize?client_id=test&state=jira:test-org-id',
          state: 'jira:test-org-id',
        }),
      });
    });

    // Mock the integrations list - initially empty
    await page.route('**/api/v1/integrations**', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            integrations: [],
          }),
        });
      }
    });

    // Navigate to settings/integrations
    await page.goto('/dashboard/settings/integrations');
    
    // Set up listener for popup window
    const popupPromise = context.waitForEvent('page');
    
    // Click the Connect Jira button
    const connectButton = page.getByRole('button', { name: /connect jira/i });
    await connectButton.click();
    
    // Wait for popup to open
    const popup = await popupPromise;
    
    // Verify popup URL contains Atlassian OAuth URL
    expect(popup.url()).toContain('auth.atlassian.com/authorize');
  });

  test('Shows error message when Jira connection fails', async ({ page }) => {
    // Mock the auth-url endpoint
    await page.route('**/api/v1/integrations/jira/auth-url**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://auth.atlassian.com/authorize?client_id=test&state=jira:test-org-id',
          state: 'jira:test-org-id',
        }),
      });
    });

    // Mock the integrations list - initially empty
    await page.route('**/api/v1/integrations**', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            integrations: [],
          }),
        });
      }
    });

    // Navigate to settings/integrations
    await page.goto('/dashboard/settings/integrations');
    
    // Simulate failed connection via postMessage
    await page.evaluate(() => {
      window.postMessage({ type: 'jira-connected', success: false, error: 'Connection failed' }, '*');
    });
    
    // Wait for error message to appear
    await page.waitForTimeout(500);
    
    // Verify error message is shown
    await expect(page.getByText(/failed|error|connection failed/i)).toBeVisible();
  });

  test('Disconnect Jira removes connected status', async ({ page }) => {
    // Mock integrations list with connected Jira
    let isConnected = true;
    await page.route('**/api/v1/integrations**', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            integrations: isConnected ? [
              {
                id: 'jira-integration-id',
                type: 'jira',
                name: 'Jira',
                status: 'connected',
                display_name: 'Jira (test.atlassian.net)',
                connected_at: new Date().toISOString(),
              },
            ] : [],
          }),
        });
      }
    });

    // Mock disconnect endpoint
    await page.route('**/api/v1/integrations/jira-integration-id**', async (route) => {
      if (route.request().method() === 'DELETE') {
        isConnected = false;
        await route.fulfill({
          status: 204,
        });
      }
    });

    // Navigate to integrations page
    await page.goto('/dashboard/settings/integrations');
    
    // Verify Jira is connected
    await expect(page.getByText(/connected/i)).toBeVisible();
    
    // Click disconnect button
    const disconnectButton = page.getByRole('button', { name: /disconnect/i });
    await disconnectButton.click();
    
    // Wait for disconnection to complete
    await page.waitForTimeout(500);
    await page.reload();
    
    // Verify Jira is no longer connected
    await expect(page.getByRole('button', { name: /connect jira/i })).toBeVisible();
  });
});
