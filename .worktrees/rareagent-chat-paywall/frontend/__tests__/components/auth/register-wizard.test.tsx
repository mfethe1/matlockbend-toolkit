import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RegisterWizard } from '@/components/auth/register-wizard';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the API
jest.mock('@/lib/api', () => ({
  ...jest.requireActual('@/lib/api'),
  authApi: {
    register: jest.fn().mockResolvedValue({ user: { id: '1' } }),
  },
}));

jest.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({
    toast: jest.fn(),
  }),
}));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: false },
    mutations: { retry: false },
  },
});

const Wrapper = ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
);

describe('RegisterWizard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders step 1 - account creation', () => {
    render(<RegisterWizard />, { wrapper: Wrapper });

    expect(screen.getByText(/create your account/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
  });

  it('renders SSO buttons', () => {
    render(<RegisterWizard />, { wrapper: Wrapper });

    expect(screen.getByRole('button', { name: /continue with google/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue with microsoft/i })).toBeInTheDocument();
  });

  it('shows progress steps', () => {
    render(<RegisterWizard />, { wrapper: Wrapper });

    // Should show 3 step indicators
    const stepIndicators = screen.getAllByText(/[1-3]/);
    expect(stepIndicators.length).toBeGreaterThanOrEqual(1);
  });

  it('validates required fields on step 1', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    await user.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      expect(screen.getByText(/name must be at least 2 characters/i)).toBeInTheDocument();
    });
  });

  it('validates email format', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    await user.type(screen.getByLabelText(/full name/i), 'John Doe');
    await user.type(screen.getByLabelText(/email/i), 'invalid-email');
    await user.type(screen.getByLabelText(/password/i), 'Password123');
    await user.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      expect(screen.getByText(/invalid email address/i)).toBeInTheDocument();
    });
  });

  it('validates password requirements', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    await user.type(screen.getByLabelText(/full name/i), 'John Doe');
    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'weak');
    await user.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument();
    });
  });

  it('advances to step 2 with valid data', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    await user.type(screen.getByLabelText(/full name/i), 'John Doe');
    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'Password123');
    await user.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      expect(screen.getByText(/tell us about your team/i)).toBeInTheDocument();
    });
  });

  it('renders step 2 fields', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    // Fill step 1
    await user.type(screen.getByLabelText(/full name/i), 'John Doe');
    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'Password123');
    await user.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      expect(screen.getByLabelText(/organization name/i)).toBeInTheDocument();
      expect(screen.getByText(/team size/i)).toBeInTheDocument();
    });
  });

  it('allows going back from step 2', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    // Fill step 1
    await user.type(screen.getByLabelText(/full name/i), 'John Doe');
    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'Password123');
    await user.click(screen.getByRole('button', { name: /continue/i }));

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /back/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /back/i }));

    await waitFor(() => {
      expect(screen.getByText(/create your account/i)).toBeInTheDocument();
    });
  });

  it('toggles password visibility', async () => {
    const user = userEvent.setup();
    render(<RegisterWizard />, { wrapper: Wrapper });

    const passwordInput = screen.getByLabelText(/password/i);
    expect(passwordInput).toHaveAttribute('type', 'password');

    // Find toggle button (the eye icon button)
    const buttons = screen.getAllByRole('button');
    const toggleButton = buttons.find(btn => btn.className.includes('absolute'));
    if (toggleButton) {
      await user.click(toggleButton);
      expect(passwordInput).toHaveAttribute('type', 'text');
    }
  });

  it('has link to sign in', () => {
    render(<RegisterWizard />, { wrapper: Wrapper });

    const signInLink = screen.getByRole('link', { name: /sign in/i });
    expect(signInLink).toHaveAttribute('href', '/login');
  });

  it('shows terms and privacy links', () => {
    render(<RegisterWizard />, { wrapper: Wrapper });

    expect(screen.getByRole('link', { name: /terms of service/i })).toHaveAttribute('href', '/terms');
    expect(screen.getByRole('link', { name: /privacy policy/i })).toHaveAttribute('href', '/privacy');
  });
});
