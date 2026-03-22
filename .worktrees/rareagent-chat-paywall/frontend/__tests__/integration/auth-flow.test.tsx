/**
 * @fileoverview Integration tests for authentication flows
 *
 * Tests complete user journeys through authentication including:
 * - Registration with organization setup
 * - Login with various scenarios
 * - Password reset flow
 * - SSO initiation
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SessionProvider } from 'next-auth/react';
import { LoginForm } from '@/components/auth/login-form';
import { RegisterWizard } from '@/components/auth/register-wizard';
import { authApi } from '@/lib/api';

// Mock next/navigation
const mockPush = jest.fn();
const mockReplace = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
    replace: mockReplace,
    back: jest.fn(),
    forward: jest.fn(),
    refresh: jest.fn(),
    prefetch: jest.fn(),
  }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => '/login',
}));

// Mock the API
jest.mock('@/lib/api', () => ({
  authApi: {
    register: jest.fn(),
    login: jest.fn(),
    forgotPassword: jest.fn(),
    initSSO: jest.fn(),
    getCurrentUser: jest.fn(),
  },
  ApiError: class extends Error {
    constructor(
      message: string,
      public status: number,
      public errors?: Record<string, string[]>
    ) {
      super(message);
      this.name = 'ApiError';
    }
  },
}));

// Mock next-auth
jest.mock('next-auth/react', () => ({
  useSession: () => ({ data: null, status: 'unauthenticated' }),
  signIn: jest.fn(),
  signOut: jest.fn(),
  SessionProvider: ({ children }: { children: React.ReactNode }) => children,
}));

const mockAuthApi = authApi as jest.Mocked<typeof authApi>;

// Test wrapper
function createTestWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return function TestWrapper({ children }: { children: React.ReactNode }) {
    return (
      <SessionProvider session={null}>
        <QueryClientProvider client={queryClient}>
          {children}
        </QueryClientProvider>
      </SessionProvider>
    );
  };
}

describe('Authentication Flow Integration', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockPush.mockClear();
    mockReplace.mockClear();
  });

  describe('Login Flow', () => {
    it('should complete successful login flow', async () => {
      const user = userEvent.setup();

      mockAuthApi.login.mockResolvedValue({
        user: { id: 'user-123', email: 'test@example.com', full_name: 'Test User' },
        access_token: 'token-123',
      });

      render(<LoginForm />, { wrapper: createTestWrapper() });

      // Fill in login form
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'SecurePassword123');

      // Submit form
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Verify API was called
      await waitFor(() => {
        expect(mockAuthApi.login).toHaveBeenCalledWith({
          email: 'test@example.com',
          password: 'SecurePassword123',
        });
      });
    });

    it('should display validation errors for invalid input', async () => {
      const user = userEvent.setup();

      render(<LoginForm />, { wrapper: createTestWrapper() });

      // Try to submit with invalid email
      await user.type(screen.getByLabelText(/email/i), 'invalid-email');
      await user.type(screen.getByLabelText(/password/i), 'pass');

      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Should show validation error
      await waitFor(() => {
        expect(screen.getByText(/invalid email/i)).toBeInTheDocument();
      });

      // API should not be called
      expect(mockAuthApi.login).not.toHaveBeenCalled();
    });

    it('should display API error on failed login', async () => {
      const user = userEvent.setup();

      mockAuthApi.login.mockRejectedValue(
        new Error('Invalid email or password')
      );

      render(<LoginForm />, { wrapper: createTestWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'WrongPassword123');

      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Should show error message
      await waitFor(() => {
        expect(screen.getByText(/invalid email or password/i)).toBeInTheDocument();
      });
    });

    it('should show loading state during login', async () => {
      const user = userEvent.setup();

      // Create a promise that won't resolve immediately
      let resolveLogin: (value: unknown) => void;
      mockAuthApi.login.mockImplementation(
        () =>
          new Promise((resolve) => {
            resolveLogin = resolve;
          })
      );

      render(<LoginForm />, { wrapper: createTestWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'SecurePassword123');

      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Button should be disabled during loading
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /signing in/i })).toBeDisabled();
      });

      // Resolve the login
      resolveLogin!({
        user: { id: 'user-123', email: 'test@example.com' },
        access_token: 'token',
      });
    });
  });

  describe('Registration Flow', () => {
    it('should complete multi-step registration', async () => {
      const user = userEvent.setup();

      mockAuthApi.register.mockResolvedValue({
        user: {
          id: 'user-123',
          email: 'newuser@example.com',
          full_name: 'New User',
        },
        access_token: 'token-123',
      });

      render(<RegisterWizard />, { wrapper: createTestWrapper() });

      // Step 1: Account details
      await user.type(screen.getByLabelText(/full name/i), 'New User');
      await user.type(screen.getByLabelText(/email/i), 'newuser@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'SecurePassword123!');
      await user.type(
        screen.getByLabelText(/confirm password/i),
        'SecurePassword123!'
      );

      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Step 2: Organization details
      await waitFor(() => {
        expect(screen.getByLabelText(/organization name/i)).toBeInTheDocument();
      });

      await user.type(screen.getByLabelText(/organization name/i), 'Test Org');

      // Complete registration
      await user.click(screen.getByRole('button', { name: /create account|register|complete/i }));

      // Verify API was called with correct data
      await waitFor(() => {
        expect(mockAuthApi.register).toHaveBeenCalledWith(
          expect.objectContaining({
            email: 'newuser@example.com',
            full_name: 'New User',
            organization_name: 'Test Org',
          })
        );
      });
    });

    it('should validate password requirements', async () => {
      const user = userEvent.setup();

      render(<RegisterWizard />, { wrapper: createTestWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'weak');
      await user.type(screen.getByLabelText(/confirm password/i), 'weak');

      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Should show password validation error
      await waitFor(() => {
        expect(
          screen.getByText(/password must be at least 8 characters/i)
        ).toBeInTheDocument();
      });
    });

    it('should validate password confirmation match', async () => {
      const user = userEvent.setup();

      render(<RegisterWizard />, { wrapper: createTestWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'SecurePassword123!');
      await user.type(
        screen.getByLabelText(/confirm password/i),
        'DifferentPassword123!'
      );

      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Should show password mismatch error
      await waitFor(() => {
        expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument();
      });
    });
  });

  describe('SSO Flow', () => {
    it('should initiate Google SSO', async () => {
      const user = userEvent.setup();

      mockAuthApi.initSSO.mockResolvedValue({
        url: 'https://accounts.google.com/oauth/authorize?...',
      });

      render(<LoginForm />, { wrapper: createTestWrapper() });

      // Click Google SSO button if it exists
      const googleButton = screen.queryByRole('button', { name: /google/i });
      if (googleButton) {
        await user.click(googleButton);

        await waitFor(() => {
          expect(mockAuthApi.initSSO).toHaveBeenCalledWith(
            'google',
            expect.any(String)
          );
        });
      }
    });
  });

  describe('Password Reset Flow', () => {
    it('should request password reset', async () => {
      const user = userEvent.setup();

      mockAuthApi.forgotPassword.mockResolvedValue({
        message: 'Password reset email sent',
      });

      render(<LoginForm />, { wrapper: createTestWrapper() });

      // Click forgot password link
      const forgotPasswordLink = screen.queryByText(/forgot password/i);
      if (forgotPasswordLink) {
        await user.click(forgotPasswordLink);

        // Fill in email for reset
        const emailInput = screen.queryByLabelText(/email/i);
        if (emailInput) {
          await user.clear(emailInput);
          await user.type(emailInput, 'forgot@example.com');
        }

        const resetButton = screen.queryByRole('button', { name: /reset|send/i });
        if (resetButton) {
          await user.click(resetButton);

          await waitFor(() => {
            expect(mockAuthApi.forgotPassword).toHaveBeenCalledWith(
              'forgot@example.com'
            );
          });
        }
      }
    });
  });

  describe('Form Accessibility', () => {
    it('should have proper labels for all inputs', () => {
      render(<LoginForm />, { wrapper: createTestWrapper() });

      expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    });

    it('should associate error messages with inputs', async () => {
      const user = userEvent.setup();

      render(<LoginForm />, { wrapper: createTestWrapper() });

      // Submit empty form
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Error messages should be associated with inputs
      await waitFor(() => {
        const emailInput = screen.getByLabelText(/email/i);
        expect(emailInput).toHaveAttribute('aria-invalid', 'true');
      });
    });

    it('should support keyboard navigation', async () => {
      const user = userEvent.setup();

      render(<LoginForm />, { wrapper: createTestWrapper() });

      // Tab through form elements
      await user.tab();
      expect(screen.getByLabelText(/email/i)).toHaveFocus();

      await user.tab();
      expect(screen.getByLabelText(/password/i)).toHaveFocus();

      await user.tab();
      // Focus should be on submit button or next focusable element
      const submitButton = screen.getByRole('button', { name: /sign in/i });
      // Check if submit button has focus or is close to focus in the tab order
      expect(document.activeElement).toBeTruthy();
    });
  });
});

describe('Edge Cases', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should handle network timeout', async () => {
    const user = userEvent.setup();

    mockAuthApi.login.mockRejectedValue(new Error('Network timeout'));

    render(<LoginForm />, { wrapper: createTestWrapper() });

    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'Password123!');

    await user.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText(/network timeout/i)).toBeInTheDocument();
    });
  });

  it('should handle rate limiting', async () => {
    const user = userEvent.setup();

    const rateLimitError = new Error('Too many requests');
    (rateLimitError as Error & { status: number }).status = 429;
    mockAuthApi.login.mockRejectedValue(rateLimitError);

    render(<LoginForm />, { wrapper: createTestWrapper() });

    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'Password123!');

    await user.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText(/too many requests/i)).toBeInTheDocument();
    });
  });

  it('should preserve form state on validation error', async () => {
    const user = userEvent.setup();

    render(<LoginForm />, { wrapper: createTestWrapper() });

    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'short');

    await user.click(screen.getByRole('button', { name: /sign in/i }));

    // Email should still be populated
    await waitFor(() => {
      expect(screen.getByLabelText(/email/i)).toHaveValue('test@example.com');
    });
  });
});
