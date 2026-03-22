import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SSOButtons } from '@/components/auth/sso-buttons';
import { signIn } from 'next-auth/react';

describe('SSOButtons', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders Google SSO button', () => {
    render(<SSOButtons />);

    expect(screen.getByRole('button', { name: /continue with google/i })).toBeInTheDocument();
  });

  it('renders Microsoft SSO button', () => {
    render(<SSOButtons />);

    expect(screen.getByRole('button', { name: /continue with microsoft/i })).toBeInTheDocument();
  });

  it('calls signIn with google provider when Google button is clicked', async () => {
    const user = userEvent.setup();
    render(<SSOButtons />);

    await user.click(screen.getByRole('button', { name: /continue with google/i }));

    expect(signIn).toHaveBeenCalledWith('google', { callbackUrl: '/dashboard' });
  });

  it('calls signIn with azure-ad provider when Microsoft button is clicked', async () => {
    const user = userEvent.setup();
    render(<SSOButtons />);

    await user.click(screen.getByRole('button', { name: /continue with microsoft/i }));

    expect(signIn).toHaveBeenCalledWith('azure-ad', { callbackUrl: '/dashboard' });
  });

  it('uses custom callbackUrl when provided', async () => {
    const user = userEvent.setup();
    render(<SSOButtons callbackUrl="/custom-callback" />);

    await user.click(screen.getByRole('button', { name: /continue with google/i }));

    expect(signIn).toHaveBeenCalledWith('google', { callbackUrl: '/custom-callback' });
  });

  it('disables buttons when disabled prop is true', () => {
    render(<SSOButtons disabled />);

    expect(screen.getByRole('button', { name: /continue with google/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /continue with microsoft/i })).toBeDisabled();
  });

  it('shows loading state when clicking a provider', async () => {
    const user = userEvent.setup();
    // Make signIn not resolve immediately
    (signIn as jest.Mock).mockImplementation(() => new Promise(() => {}));

    render(<SSOButtons />);

    await user.click(screen.getByRole('button', { name: /continue with google/i }));

    // Both buttons should be disabled during loading
    expect(screen.getByRole('button', { name: /continue with google/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /continue with microsoft/i })).toBeDisabled();
  });
});
