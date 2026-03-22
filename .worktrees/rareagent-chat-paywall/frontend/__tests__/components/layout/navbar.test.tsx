import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Navbar } from '@/components/layout/navbar';
import { useSession, signOut } from 'next-auth/react';

// Mock useSession to control authentication state
jest.mock('next-auth/react', () => ({
  useSession: jest.fn(),
  signOut: jest.fn(),
}));

describe('Navbar', () => {
  describe('when user is not authenticated', () => {
    beforeEach(() => {
      (useSession as jest.Mock).mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });
    });

    it('renders the logo', () => {
      render(<Navbar />);

      expect(screen.getByText('JiraFlow')).toBeInTheDocument();
    });

    it('renders navigation links', () => {
      render(<Navbar />);

      expect(screen.getByRole('link', { name: /features/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /pricing/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /docs/i })).toBeInTheDocument();
    });

    it('renders sign in button', () => {
      render(<Navbar />);

      expect(screen.getByRole('link', { name: /sign in/i })).toBeInTheDocument();
    });

    it('renders start free button', () => {
      render(<Navbar />);

      expect(screen.getByRole('link', { name: /start free/i })).toBeInTheDocument();
    });

    it('sign in links to login page', () => {
      render(<Navbar />);

      const signInLink = screen.getByRole('link', { name: /sign in/i });
      expect(signInLink).toHaveAttribute('href', '/login');
    });

    it('start free links to register page', () => {
      render(<Navbar />);

      const startFreeLink = screen.getByRole('link', { name: /start free/i });
      expect(startFreeLink).toHaveAttribute('href', '/register');
    });
  });

  describe('when user is authenticated', () => {
    beforeEach(() => {
      (useSession as jest.Mock).mockReturnValue({
        data: {
          user: {
            id: '1',
            name: 'John Doe',
            email: 'john@example.com',
            image: null,
          },
        },
        status: 'authenticated',
      });
    });

    it('renders user name', () => {
      render(<Navbar />);

      expect(screen.getByText('John Doe')).toBeInTheDocument();
    });

    it('renders avatar with fallback', () => {
      render(<Navbar />);

      expect(screen.getByText('J')).toBeInTheDocument();
    });

    it('does not render sign in button', () => {
      render(<Navbar />);

      expect(screen.queryByRole('link', { name: /^sign in$/i })).not.toBeInTheDocument();
    });

    it('opens dropdown menu on click', async () => {
      const user = userEvent.setup();
      render(<Navbar />);

      await user.click(screen.getByText('John Doe'));

      expect(screen.getByText('Dashboard')).toBeInTheDocument();
      expect(screen.getByText('Settings')).toBeInTheDocument();
      expect(screen.getByText('Billing')).toBeInTheDocument();
      expect(screen.getByText('Sign out')).toBeInTheDocument();
    });

    it('calls signOut when sign out is clicked', async () => {
      const user = userEvent.setup();
      render(<Navbar />);

      await user.click(screen.getByText('John Doe'));
      await user.click(screen.getByText('Sign out'));

      expect(signOut).toHaveBeenCalledWith({ callbackUrl: '/' });
    });
  });

  describe('mobile menu', () => {
    beforeEach(() => {
      (useSession as jest.Mock).mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });
    });

    it('renders mobile menu button', () => {
      render(<Navbar />);

      // The mobile menu button should exist (it's hidden on desktop with CSS)
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThan(0);
    });

    it('toggles mobile menu on button click', async () => {
      const user = userEvent.setup();
      render(<Navbar />);

      // Find the mobile menu toggle button (first button in nav)
      const menuButton = screen.getAllByRole('button')[0];
      await user.click(menuButton);

      // Mobile menu should now be visible with links
      const mobileLinks = screen.getAllByRole('link', { name: /features/i });
      expect(mobileLinks.length).toBeGreaterThanOrEqual(1);
    });
  });
});
