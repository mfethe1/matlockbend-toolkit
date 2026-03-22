import { fireEvent, render, screen } from '@testing-library/react';
import { LoginForm } from '@/components/auth/login-form';

jest.mock('@/components/auth/sso-buttons', () => ({
  SSOButtons: () => null,
}));

describe('LoginForm caps lock warning', () => {
  it('shows a warning when Caps Lock is active in password field', () => {
    render(<LoginForm />);

    const passwordInput = screen.getByPlaceholderText(/enter your password/i);

    fireEvent.keyUp(passwordInput, { key: 'CapsLock' });

    expect(screen.getByText(/caps lock is on/i)).toBeInTheDocument();
  });
});
