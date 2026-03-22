import { test, expect } from '@playwright/test';
import { LoginPage } from './pages/login.page';
import { TicketsPage } from './pages/tickets.page';

// Mock Data
const MOCK_TICKETS = [
  {
    id: 'T-101',
    title: 'Fix login page layout',
    status: 'OPEN',
    priority: 'HIGH',
    assignee: { name: 'Alice', avatar: 'https://i.pravatar.cc/150?u=alice' },
    created_at: new Date().toISOString(),
  },
  {
    id: 'T-102',
    title: 'Update documentation',
    status: 'IN_PROGRESS',
    priority: 'LOW',
    assignee: { name: 'Bob', avatar: 'https://i.pravatar.cc/150?u=bob' },
    created_at: new Date().toISOString(),
  },
];

test.describe('Tickets Management', () => {
  let loginPage: LoginPage;
  let ticketsPage: TicketsPage;

  test.beforeEach(async ({ page }) => {
    loginPage = new LoginPage(page);
    ticketsPage = new TicketsPage(page);

    // Mock Tickets API
    await page.route('**/api/**/tickets*', async (route) => {
      const url = route.request().url();
      if (url.includes('page')) {
         // Handle pagination if needed
      }
      
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
            tickets: MOCK_TICKETS,
            total: MOCK_TICKETS.length,
            page: 1,
            limit: 50
        }),
      });
    });

    // Mock Login (skip actual auth flow if possible, or simulate it)
    // For this test, we assume standard login flow works or we mock the auth session.
    // Since we are mocking the network, we might need to mock the /api/auth/session or similar if NextAuth is used.
    // However, simplest is to just perform the login via UI as implemented in LoginPage.
    
    // Mock Auth Session to bypass login screen if possible? 
    // Usually E2E tests go through the login screen once or use a global setup.
    // We'll use the loginPage helper.
    
    // Mock user session endpoint
    await page.route('**/api/auth/session', async (route) => {
        await route.fulfill({
            status: 200,
            body: JSON.stringify({
                user: { name: "Test User", email: "test@example.com", id: "user-123" },
                accessToken: "mock-access-token",
                expires: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString()
            })
        });
    });

    // Mock Login API call
    await page.route('**/api/v1/auth/login', async (route) => {
        await route.fulfill({
            status: 200,
            body: JSON.stringify({
                access_token: "mock-access-token",
                token_type: "bearer",
                user: {
                    id: "user-123",
                    email: "test@example.com",
                    full_name: "Test User",
                    is_active: true,
                    is_verified: true,
                    created_at: new Date().toISOString()
                }
            })
        });
    });

    await loginPage.goto();
    // If mocking session, we might be redirected immediately or need to manually go to dashboard
    // If the app checks session on load.
    
    // Let's assume we need to "log in"
    await loginPage.login('test@example.com', 'password');
    // Note: If the real backend is down, the login POST will fail unless we mock that too.
    
    await page.route('**/api/auth/callback/credentials', async (route) => {
         await route.fulfill({ status: 200, body: JSON.stringify({ url: 'http://localhost:3000/dashboard' }) });
    });
  });

  test('should display a list of tickets', async ({ page }) => {
    await ticketsPage.goto();
    
    // In a TDD scenario where the page doesn't exist yet, this will fail.
    // We expect to see the list.
    await expect(page).toHaveURL(/\/dashboard\/tickets/);
    await ticketsPage.expectTicketsVisible();
    
    // Verify specific ticket is present
    await expect(ticketsPage.getTicketRow('Fix login page layout')).toBeVisible();
    await expect(ticketsPage.getTicketRow('Update documentation')).toBeVisible();
  });

  test('should handle empty state', async ({ page }) => {
    // Override mock for this test
    await page.route('**/api/**/tickets*', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({ tickets: [], total: 0 }),
      });
    });

    await ticketsPage.goto();
    await ticketsPage.expectEmptyState();
  });
});
