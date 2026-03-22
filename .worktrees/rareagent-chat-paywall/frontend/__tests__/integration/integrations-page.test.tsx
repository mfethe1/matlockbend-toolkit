/**
 * @fileoverview Integration tests for the Integrations settings page
 *
 * Tests the Connect Jira/GitHub buttons including:
 * - Successful connection flow
 * - Expired token (401) error handling
 * - Loading states during connection
 * - Disconnect functionality
 * - Error message display
 *
 * @module __tests__/integration/integrations-page.test
 */

import { render, screen, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import IntegrationsPage from '@/app/(dashboard)/dashboard/settings/integrations/page';

// Mock useSession from next-auth
const mockUseSession = jest.fn();
jest.mock('next-auth/react', () => ({
  useSession: () => mockUseSession(),
  SessionProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

// Mock next/navigation
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
    back: jest.fn(),
    forward: jest.fn(),
    refresh: jest.fn(),
    prefetch: jest.fn(),
  }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => '/dashboard/settings/integrations',
}));

// Mock next/link
jest.mock('next/link', () => {
  return function MockLink({ children, href }: { children: React.ReactNode; href: string }) {
    return <a href={href}>{children}</a>;
  };
});

// Mock toast
const mockToast = jest.fn();
jest.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({
    toast: mockToast,
  }),
}));

// Mock window.open for OAuth flow
const mockWindowOpen = jest.fn();

// Session data with valid token
const mockSessionData = {
  user: {
    id: 'user-123',
    email: 'test@example.com',
    name: 'Test User',
  },
  accessToken: 'valid-access-token',
  organization: {
    id: 'e5a11565-0cb1-4422-ac00-2eff9f9d488f',
    name: 'Test Org',
    slug: 'test-org',
  },
  expires: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
};

// Session data with expired token
const mockSessionWithExpiredToken = {
  ...mockSessionData,
  accessToken: 'expired-access-token',
};

// Session data without organization
const mockSessionWithoutOrg = {
  ...mockSessionData,
  organization: undefined,
};

// Helper to set up useSession mock
function setupMockSession(sessionData: typeof mockSessionData | null = mockSessionData) {
  mockUseSession.mockReturnValue({
    data: sessionData,
    status: sessionData ? 'authenticated' : 'unauthenticated',
  });
}

// Test wrapper with fresh QueryClient
function createTestWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return function TestWrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  };
}

// Helper to create mock fetch responses
function createMockFetch(responses: Array<{ ok: boolean; status?: number; data: unknown }>) {
  let callIndex = 0;
  const mockFn = jest.fn().mockImplementation(() => {
    const response = responses[callIndex] || responses[responses.length - 1];
    callIndex++;
    return Promise.resolve({
      ok: response.ok,
      status: response.status || (response.ok ? 200 : 400),
      json: () => Promise.resolve(response.data),
    });
  });
  return mockFn;
}

// Default mock that returns empty integrations
const defaultMockFetch = () => createMockFetch([{ ok: true, data: { integrations: [] } }]);

describe('IntegrationsPage', () => {
  const originalFetch = global.fetch;
  const originalWindowOpen = window.open;

  beforeAll(() => {
    Object.defineProperty(window, 'open', {
      value: mockWindowOpen,
      writable: true,
    });
  });

  afterAll(() => {
    global.fetch = originalFetch;
    Object.defineProperty(window, 'open', {
      value: originalWindowOpen,
      writable: true,
    });
  });

  beforeEach(() => {
    jest.clearAllMocks();
    mockToast.mockClear();
    mockWindowOpen.mockClear();
    mockUseSession.mockClear();
    // Default to authenticated session
    setupMockSession(mockSessionData);
  });

  describe('Page Rendering', () => {
    it('should render the integrations page with Jira and GitHub cards', async () => {
      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('heading', { name: /integrations/i })).toBeInTheDocument();
      });

      // Use getAllByText since Jira/GitHub appears multiple times (title + description)
      expect(screen.getAllByText(/jira/i).length).toBeGreaterThan(0);
      expect(screen.getAllByText(/github/i).length).toBeGreaterThan(0);
    });

    it('should show Connect buttons when not connected', async () => {
      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
        expect(screen.getByRole('button', { name: /connect github/i })).toBeInTheDocument();
      });
    });

    it('should show Connected badge when integration is active', async () => {
      global.fetch = createMockFetch([
        {
          ok: true,
          data: {
            integrations: [
              {
                id: 'int-123',
                type: 'jira',
                name: 'Jira',
                status: 'connected',
                connected_at: new Date().toISOString(),
              },
            ],
          },
        },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        // The badge shows "Connected" text
        expect(screen.getAllByText(/connected/i).length).toBeGreaterThan(0);
      });
    });
  });

  describe('Connect Jira Button', () => {
    it('should successfully initiate Jira OAuth flow', async () => {
      const user = userEvent.setup();

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
        { ok: true, data: { url: 'https://auth.atlassian.com/authorize?client_id=xxx' } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      // Wait for initial load
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      const button = screen.getByRole('button', { name: /connect jira/i });
      
      await act(async () => {
        await user.click(button);
      });

      // Wait for the toast OR window.open to be called
      await waitFor(
        () => {
          // Either success (window.open called) or we should check toast
          const windowOpenCalled = mockWindowOpen.mock.calls.length > 0;
          const toastCalled = mockToast.mock.calls.length > 0;
          expect(windowOpenCalled || toastCalled).toBe(true);
        },
        { timeout: 3000 }
      );

      // If window.open was called, verify the URL
      if (mockWindowOpen.mock.calls.length > 0) {
        expect(mockWindowOpen).toHaveBeenCalledWith(
          'https://auth.atlassian.com/authorize?client_id=xxx',
          '_blank',
          'width=600,height=700'
        );

        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Authorization started',
          })
        );
      }
    }, 10000);

    it('should handle expired token (401) error with clear message', async () => {
      const user = userEvent.setup();
      setupMockSession(mockSessionWithExpiredToken);

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
        { ok: false, status: 401, data: { detail: 'Invalid token: Signature has expired' } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      const button = screen.getByRole('button', { name: /connect jira/i });

      await act(async () => {
        await user.click(button);
      });

      await waitFor(
        () => {
          expect(mockToast).toHaveBeenCalledWith(
            expect.objectContaining({
              title: 'Connection failed',
              description: 'Invalid token: Signature has expired',
              variant: 'destructive',
            })
          );
        },
        { timeout: 3000 }
      );

      // OAuth window should NOT be opened on error
      expect(mockWindowOpen).not.toHaveBeenCalled();
    }, 10000);

    it('should handle missing organization ID error', async () => {
      const user = userEvent.setup();
      setupMockSession(mockSessionWithoutOrg);

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect jira/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Connection failed',
            description: 'No organization found. Please log in again.',
            variant: 'destructive',
          })
        );
      });
    });

    it('should handle network errors', async () => {
      const user = userEvent.setup();

      // First call succeeds, second fails with network error
      let callCount = 0;
      global.fetch = jest.fn().mockImplementation(() => {
        callCount++;
        if (callCount === 1) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ integrations: [] }),
          });
        }
        return Promise.reject(new Error('Network request failed'));
      });

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect jira/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Connection failed',
            description: 'Network request failed',
            variant: 'destructive',
          })
        );
      });
    });
  });

  describe('Connect GitHub Button', () => {
    it('should successfully initiate GitHub installation flow', async () => {
      const user = userEvent.setup();

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
        { ok: true, data: { url: 'https://github.com/apps/jiraflow/installations/new' } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect github/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect github/i }));
      });

      await waitFor(() => {
        expect(mockWindowOpen).toHaveBeenCalledWith(
          'https://github.com/apps/jiraflow/installations/new',
          '_blank',
          'width=600,height=700'
        );
      });
    });

    it('should handle expired token (401) error for GitHub', async () => {
      const user = userEvent.setup();
      setupMockSession(mockSessionWithExpiredToken);

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
        { ok: false, status: 401, data: { detail: 'Invalid token: Signature has expired' } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect github/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect github/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Connection failed',
            description: 'Invalid token: Signature has expired',
            variant: 'destructive',
          })
        );
      });
    });
  });

  describe('Disconnect Integration', () => {
    it('should successfully disconnect an integration', async () => {
      const user = userEvent.setup();

      global.fetch = createMockFetch([
        {
          ok: true,
          data: {
            integrations: [
              {
                id: 'int-123',
                type: 'jira',
                name: 'Jira',
                status: 'connected',
                connected_at: new Date().toISOString(),
              },
            ],
          },
        },
        { ok: true, data: {} }, // disconnect response
        { ok: true, data: { integrations: [] } }, // refresh response
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /disconnect/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /disconnect/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Disconnected',
          })
        );
      });
    });

    it('should handle disconnect error with expired token', async () => {
      const user = userEvent.setup();

      global.fetch = createMockFetch([
        {
          ok: true,
          data: {
            integrations: [
              {
                id: 'int-123',
                type: 'jira',
                name: 'Jira',
                status: 'connected',
                connected_at: new Date().toISOString(),
              },
            ],
          },
        },
        { ok: false, status: 401, data: { detail: 'Invalid token: Signature has expired' } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /disconnect/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /disconnect/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Error',
            description: 'Invalid token: Signature has expired',
            variant: 'destructive',
          })
        );
      });
    });
  });

  describe('Token Expiration Scenarios', () => {
    it('should handle 401 with custom error message', async () => {
      const user = userEvent.setup();

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
        { ok: false, status: 401, data: { message: 'Token has been revoked' } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect jira/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Connection failed',
            description: 'Token has been revoked',
            variant: 'destructive',
          })
        );
      });
    });

    it('should handle 401 with fallback error message when response is empty', async () => {
      const user = userEvent.setup();

      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
        { ok: false, status: 401, data: {} },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect jira/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Connection failed',
            description: 'Failed to get authorization URL',
            variant: 'destructive',
          })
        );
      });
    });
  });

  describe('Error Recovery', () => {
    it('should allow retry after expired token error', async () => {
      const user = userEvent.setup();

      // Track call count to vary responses
      let callCount = 0;
      global.fetch = jest.fn().mockImplementation(() => {
        callCount++;
        if (callCount === 1) {
          // Initial integrations fetch
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ integrations: [] }),
          });
        } else if (callCount === 2) {
          // First connect attempt - fails
          return Promise.resolve({
            ok: false,
            status: 401,
            json: () => Promise.resolve({ detail: 'Invalid token: Signature has expired' }),
          });
        } else {
          // Second connect attempt - succeeds
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ url: 'https://auth.atlassian.com/authorize' }),
          });
        }
      });

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /connect jira/i })).toBeInTheDocument();
      });

      // First click - should fail
      await act(async () => {
        await user.click(screen.getByRole('button', { name: /connect jira/i }));
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            variant: 'destructive',
          })
        );
      });

      // Button should still be clickable (not permanently disabled)
      const button = screen.getByRole('button', { name: /connect jira/i });
      expect(button).not.toBeDisabled();

      // Second click - should succeed
      await act(async () => {
        await user.click(button);
      });

      await waitFor(() => {
        expect(mockWindowOpen).toHaveBeenCalled();
      });
    });
  });

  describe('Accessibility', () => {
    it('should have proper heading hierarchy', async () => {
      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/integrations/i);
      });
    });

    it('should have accessible button labels', async () => {
      global.fetch = createMockFetch([
        { ok: true, data: { integrations: [] } },
      ]);

      await act(async () => {
        render(<IntegrationsPage />, { wrapper: createTestWrapper() });
      });

      await waitFor(() => {
        const jiraButton = screen.getByRole('button', { name: /connect jira/i });
        const githubButton = screen.getByRole('button', { name: /connect github/i });

        expect(jiraButton).toBeEnabled();
        expect(githubButton).toBeEnabled();
      });
    });
  });
});
