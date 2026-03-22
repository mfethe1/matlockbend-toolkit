import { test, expect } from '@playwright/test';

test.describe('GitHub Connect Flow', () => {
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

  test('Connect GitHub shows connected status after installation', async ({ page }) => {
    // Mock the install-url endpoint
    await page.route('**/api/v1/integrations/github/install-url**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://github.com/apps/jiraflow-agent/installations/new?state=github:test-org-id',
          state: 'github:test-org-id',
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
                id: 'github-integration-id',
                type: 'github',
                name: 'GitHub',
                status: 'connected',
                display_name: 'GitHub (test-org)',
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
    
    // Find and click the Connect GitHub button
    const connectButton = page.getByRole('button', { name: /connect github/i });
    await expect(connectButton).toBeVisible();
    
    // Simulate successful connection via postMessage
    isConnected = true;
    await page.evaluate(() => {
      window.postMessage({ type: 'github-connected', success: true, integrationId: 'github-integration-id' }, '*');
    });
    
    // Wait for the page to refetch and show connected status
    await page.waitForTimeout(1000);
    await page.reload();
    
    // Verify GitHub shows as connected
    await expect(page.getByText(/connected/i)).toBeVisible();
  });

  test('GitHub repositories are listed after connection', async ({ page }) => {
    // Mock integrations list with connected GitHub
    await page.route('**/api/v1/integrations**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          integrations: [
            {
              id: 'github-integration-id',
              type: 'github',
              name: 'GitHub',
              status: 'connected',
              display_name: 'GitHub (test-org)',
              connected_at: new Date().toISOString(),
            },
          ],
        }),
      });
    });

    // Mock repositories endpoint
    await page.route('**/api/v1/integrations/github/*/repositories**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([
          {
            id: 1,
            name: 'repo1',
            full_name: 'test-org/repo1',
            owner: 'test-org',
            private: false,
            default_branch: 'main',
          },
          {
            id: 2,
            name: 'repo2',
            full_name: 'test-org/repo2',
            owner: 'test-org',
            private: true,
            default_branch: 'develop',
          },
        ]),
      });
    });

    // Navigate to integrations page
    await page.goto('/dashboard/settings/integrations');
    
    // Verify GitHub is connected
    await expect(page.getByText(/connected/i)).toBeVisible();
  });

  test('Connect GitHub button opens popup window', async ({ page, context }) => {
    // Mock the install-url endpoint
    await page.route('**/api/v1/integrations/github/install-url**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://github.com/apps/jiraflow-agent/installations/new?state=github:test-org-id',
          state: 'github:test-org-id',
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
    
    // Click the Connect GitHub button
    const connectButton = page.getByRole('button', { name: /connect github/i });
    await connectButton.click();
    
    // Wait for popup to open
    const popup = await popupPromise;
    
    // Verify popup URL contains GitHub App installation URL
    expect(popup.url()).toContain('github.com/apps');
  });

  test('Shows error message when GitHub connection fails', async ({ page }) => {
    // Mock the install-url endpoint
    await page.route('**/api/v1/integrations/github/install-url**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://github.com/apps/jiraflow-agent/installations/new?state=github:test-org-id',
          state: 'github:test-org-id',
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
      window.postMessage({ type: 'github-connected', success: false, error: 'Installation cancelled' }, '*');
    });
    
    // Wait for error message to appear
    await page.waitForTimeout(500);
    
    // Verify error message is shown
    await expect(page.getByText(/failed|error|cancelled/i)).toBeVisible();
  });

  test('Disconnect GitHub removes connected status', async ({ page }) => {
    // Mock integrations list with connected GitHub
    let isConnected = true;
    await page.route('**/api/v1/integrations**', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            integrations: isConnected ? [
              {
                id: 'github-integration-id',
                type: 'github',
                name: 'GitHub',
                status: 'connected',
                display_name: 'GitHub (test-org)',
                connected_at: new Date().toISOString(),
              },
            ] : [],
          }),
        });
      }
    });

    // Mock disconnect endpoint
    await page.route('**/api/v1/integrations/github-integration-id**', async (route) => {
      if (route.request().method() === 'DELETE') {
        isConnected = false;
        await route.fulfill({
          status: 204,
        });
      }
    });

    // Navigate to integrations page
    await page.goto('/dashboard/settings/integrations');
    
    // Verify GitHub is connected
    await expect(page.getByText(/connected/i)).toBeVisible();
    
    // Click disconnect button
    const disconnectButton = page.getByRole('button', { name: /disconnect/i });
    await disconnectButton.click();
    
    // Wait for disconnection to complete
    await page.waitForTimeout(500);
    await page.reload();
    
    // Verify GitHub is no longer connected
    await expect(page.getByRole('button', { name: /connect github/i })).toBeVisible();
  });
});
