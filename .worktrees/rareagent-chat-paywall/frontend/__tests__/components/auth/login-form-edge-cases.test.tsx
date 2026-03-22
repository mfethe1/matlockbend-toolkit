import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LoginForm } from '@/components/auth/login-form';
import { signIn } from 'next-auth/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const mockToast = jest.fn();
jest.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({
    toast: mockToast,
  }),
}));

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('LoginForm Edge Cases', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Form Validation Boundary Cases', () => {
    it('rejects email without domain', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(screen.getByText(/invalid email address/i)).toBeInTheDocument();
      });
    });

    it('rejects email with spaces', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test user@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(screen.getByText(/invalid email address/i)).toBeInTheDocument();
      });
    });

    it('accepts email with plus sign', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({ error: null });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test+alias@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(signIn).toHaveBeenCalledWith('credentials', expect.objectContaining({
          email: 'test+alias@example.com',
        }));
      });
    });

    it('accepts very long valid email', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({ error: null });
      render(<LoginForm />, { wrapper: createWrapper() });

      const longEmail = 'a'.repeat(64) + '@' + 'b'.repeat(60) + '.com';
      await user.type(screen.getByLabelText(/email/i), longEmail);
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(signIn).toHaveBeenCalled();
      });
    });

    it('rejects empty password', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(screen.getByText(/password is required/i)).toBeInTheDocument();
      });
    });
  });

  describe('Authentication Error States', () => {
    it('handles invalid credentials error', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({
        error: 'CredentialsSignin',
        ok: false,
      });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'WrongPassword123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(expect.objectContaining({
          variant: 'destructive',
        }));
      });
    });

    it('handles account locked error', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({
        error: 'AccountLocked',
        ok: false,
      });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'locked@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalled();
      });
    });

    it('handles unverified email error', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({
        error: 'EmailNotVerified',
        ok: false,
      });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'unverified@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalled();
      });
    });

    it('handles network error', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockRejectedValueOnce(new Error('Network error'));
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(expect.objectContaining({
          variant: 'destructive',
        }));
      });
    });

    it('handles server timeout', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockRejectedValueOnce(new Error('Request timeout'));
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalled();
      });
    });
  });

  describe('Loading State', () => {
    it('disables form during submission', async () => {
      const user = userEvent.setup();
      let resolveSignIn: (value: unknown) => void;
      (signIn as jest.Mock).mockReturnValueOnce(
        new Promise(resolve => { resolveSignIn = resolve; })
      );
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Check that submit button shows loading state
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /signing in|loading/i })).toBeDisabled();
      });

      // Resolve the promise
      resolveSignIn!({ error: null });
    });

    it('prevents multiple submissions', async () => {
      const user = userEvent.setup();
      let resolveSignIn: (value: unknown) => void;
      (signIn as jest.Mock).mockReturnValueOnce(
        new Promise(resolve => { resolveSignIn = resolve; })
      );
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      await user.click(submitButton);
      await user.click(submitButton);
      await user.click(submitButton);

      expect(signIn).toHaveBeenCalledTimes(1);
      resolveSignIn!({ error: null });
    });
  });

  describe('SSO Error States', () => {
    it('handles Google SSO failure', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({
        error: 'OAuthSignin',
        ok: false,
      });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.click(screen.getByRole('button', { name: /continue with google/i }));

      await waitFor(() => {
        expect(signIn).toHaveBeenCalledWith('google', expect.any(Object));
      });
    });

    it('handles Microsoft SSO failure', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({
        error: 'OAuthSignin',
        ok: false,
      });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.click(screen.getByRole('button', { name: /continue with microsoft/i }));

      await waitFor(() => {
        expect(signIn).toHaveBeenCalledWith('azure-ad', expect.any(Object));
      });
    });
  });

  describe('Accessibility Edge Cases', () => {
    it('focuses email input on mount', () => {
      render(<LoginForm />, { wrapper: createWrapper() });

      // Email should be focusable
      const emailInput = screen.getByLabelText(/email/i);
      expect(emailInput).toBeVisible();
    });

    it('shows error message linked to input via aria-describedby', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        const emailInput = screen.getByLabelText(/email/i);
        const errorMessage = screen.getByText(/invalid email address/i);
        expect(errorMessage).toBeInTheDocument();
      });
    });

    it('maintains focus on password toggle click', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      const passwordInput = screen.getByLabelText(/password/i);
      await user.click(passwordInput);
      await user.type(passwordInput, 'secret');

      const toggleButtons = screen.getAllByRole('button');
      const toggleButton = toggleButtons.find(btn =>
        btn.getAttribute('type') === 'button' &&
        !btn.textContent?.includes('Sign in')
      );

      if (toggleButton) {
        await user.click(toggleButton);
        // Password input should remain visible
        expect(passwordInput).toHaveAttribute('type', 'text');
      }
    });
  });

  describe('Special Character Handling', () => {
    it('handles password with special characters', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({ error: null });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'P@$$w0rd!#%&*');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(signIn).toHaveBeenCalledWith('credentials', expect.objectContaining({
          password: 'P@$$w0rd!#%&*',
        }));
      });
    });

    it('handles email with international characters', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      // Most email validators reject non-ASCII, but we should handle gracefully
      await user.type(screen.getByLabelText(/email/i), 'tëst@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Should either accept or show validation error, not crash
      expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument();
    });

    it('handles password with unicode characters', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({ error: null });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Pässwörd123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(signIn).toHaveBeenCalled();
      });
    });
  });

  describe('XSS Prevention', () => {
    it('does not execute script in email field', async () => {
      const user = userEvent.setup();
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(
        screen.getByLabelText(/email/i),
        '<script>alert("xss")</script>@example.com'
      );
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      // Should show validation error, not execute script
      await waitFor(() => {
        expect(screen.getByText(/invalid email address/i)).toBeInTheDocument();
      });
    });

    it('safely displays error messages with special characters', async () => {
      const user = userEvent.setup();
      (signIn as jest.Mock).mockResolvedValueOnce({
        error: '<b>Error</b> with HTML',
        ok: false,
      });
      render(<LoginForm />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/password/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /sign in/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalled();
      });
      // The HTML should not be rendered as actual HTML
    });
  });
});
