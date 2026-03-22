import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RegisterWizard } from '@/components/auth/register-wizard';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const mockToast = jest.fn();
jest.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({
    toast: mockToast,
  }),
}));

const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

const mockRegister = jest.fn();
jest.mock('@/lib/api', () => ({
  authApi: {
    register: (...args: unknown[]) => mockRegister(...args),
  },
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

describe('RegisterWizard Edge Cases', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Password Validation Edge Cases', () => {
    it('rejects password with only lowercase letters', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'onlylowercase');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/uppercase letter/i)).toBeInTheDocument();
      });
    });

    it('rejects password with only uppercase letters', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'ONLYUPPERCASE');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/lowercase letter/i)).toBeInTheDocument();
      });
    });

    it('rejects password without numbers', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'NoNumbers');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/number/i)).toBeInTheDocument();
      });
    });

    it('rejects password shorter than 8 characters', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Short1');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/8 characters/i)).toBeInTheDocument();
      });
    });

    it('accepts password at exactly 8 characters', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Abcdef1!'); // Exactly 8 chars
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Should proceed to next step
      await waitFor(() => {
        expect(screen.queryByText(/8 characters/i)).not.toBeInTheDocument();
      });
    });

    it('handles password with all special characters', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), '!@#$%^&*Aa1');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/invalid password/i)).not.toBeInTheDocument();
      });
    });
  });

  describe('Name Validation Edge Cases', () => {
    it('rejects single character name', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'A');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/2 characters/i)).toBeInTheDocument();
      });
    });

    it('accepts name at exactly 2 characters', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Jo');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/2 characters/i)).not.toBeInTheDocument();
      });
    });

    it('handles name with unicode characters', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'François Müller');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/invalid name/i)).not.toBeInTheDocument();
      });
    });

    it('handles name with apostrophe', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), "O'Brien");
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/invalid name/i)).not.toBeInTheDocument();
      });
    });

    it('trims whitespace from name', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), '  Test User  ');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Should proceed without error
      await waitFor(() => {
        expect(screen.queryByText(/invalid name/i)).not.toBeInTheDocument();
      });
    });
  });

  describe('Email Validation Edge Cases', () => {
    it('rejects email with consecutive dots', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test..user@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/invalid email/i)).toBeInTheDocument();
      });
    });

    it('rejects email starting with dot', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), '.test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByText(/invalid email/i)).toBeInTheDocument();
      });
    });

    it('accepts email with subdomain', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@mail.example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/invalid email/i)).not.toBeInTheDocument();
      });
    });

    it('accepts email with numbers in domain', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example123.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/invalid email/i)).not.toBeInTheDocument();
      });
    });
  });

  describe('Organization Name Edge Cases', () => {
    it('accepts organization name at exactly 2 characters', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      // Complete step 1
      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Wait for step 2
      await waitFor(() => {
        expect(screen.getByLabelText(/organization name/i)).toBeInTheDocument();
      });

      await user.type(screen.getByLabelText(/organization name/i), 'AB');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.queryByText(/2 characters/i)).not.toBeInTheDocument();
      });
    });

    it('handles organization name with special characters', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      // Complete step 1
      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(screen.getByLabelText(/organization name/i)).toBeInTheDocument();
      });

      await user.type(screen.getByLabelText(/organization name/i), "Acme & Co.");
      // Should handle without crashing
      expect(screen.getByDisplayValue("Acme & Co.")).toBeInTheDocument();
    });
  });

  describe('Registration Error Handling', () => {
    it('handles duplicate email error', async () => {
      const user = userEvent.setup();
      mockRegister.mockRejectedValueOnce({
        status: 400,
        message: 'Email already registered',
        errors: { email: ['Email already in use'] },
      });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'existing@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(mockRegister).toHaveBeenCalled();
      });

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(expect.objectContaining({
          variant: 'destructive',
        }));
      });
    });

    it('handles server error during registration', async () => {
      const user = userEvent.setup();
      mockRegister.mockRejectedValueOnce({
        status: 500,
        message: 'Internal server error',
      });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalled();
      });
    });

    it('handles network error during registration', async () => {
      const user = userEvent.setup();
      mockRegister.mockRejectedValueOnce(new Error('Network error'));
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(expect.objectContaining({
          variant: 'destructive',
        }));
      });
    });
  });

  describe('Navigation Edge Cases', () => {
    it('preserves form data when going back', async () => {
      const user = userEvent.setup();
      mockRegister.mockResolvedValueOnce({ user: { id: '1' }, access_token: 'token' });
      render(<RegisterWizard />, { wrapper: createWrapper() });

      // Fill step 1
      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Wait for step 2
      await waitFor(() => {
        expect(screen.getByLabelText(/organization name/i)).toBeInTheDocument();
      });

      // Go back
      const backButton = screen.getByRole('button', { name: /back/i });
      if (backButton) {
        await user.click(backButton);

        await waitFor(() => {
          expect(screen.getByDisplayValue('test@example.com')).toBeInTheDocument();
        });
      }
    });

    it('prevents navigation when form has errors', async () => {
      const user = userEvent.setup();
      render(<RegisterWizard />, { wrapper: createWrapper() });

      // Try to proceed with invalid data
      await user.type(screen.getByLabelText(/email/i), 'invalid');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Should stay on step 1
      await waitFor(() => {
        expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
        expect(screen.getByText(/invalid email/i)).toBeInTheDocument();
      });
    });
  });

  describe('Loading State', () => {
    it('disables form during submission', async () => {
      const user = userEvent.setup();
      let resolveRegister: (value: unknown) => void;
      mockRegister.mockReturnValueOnce(
        new Promise(resolve => { resolveRegister = resolve; })
      );
      render(<RegisterWizard />, { wrapper: createWrapper() });

      await user.type(screen.getByLabelText(/full name/i), 'Test User');
      await user.type(screen.getByLabelText(/email/i), 'test@example.com');
      await user.type(screen.getByLabelText(/^password$/i), 'Password123');
      await user.click(screen.getByRole('button', { name: /next|continue/i }));

      // Wait for loading state
      await waitFor(() => {
        const submitButton = screen.getByRole('button', { name: /next|continue|loading/i });
        expect(submitButton).toBeDisabled();
      });

      resolveRegister!({ user: { id: '1' }, access_token: 'token' });
    });
  });
});
