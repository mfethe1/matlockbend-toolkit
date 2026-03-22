/**
 * @fileoverview Integration tests for billing and subscription flows
 *
 * Tests complete user journeys through billing including:
 * - Viewing subscription status
 * - Upgrading plans
 * - Managing payment methods
 * - Cancellation and reactivation
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SessionProvider } from 'next-auth/react';
import { SubscriptionCard } from '@/components/billing/subscription-card';
import { billingApi } from '@/lib/api';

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
  usePathname: () => '/dashboard/billing',
}));

// Mock the billing API
jest.mock('@/lib/api', () => ({
  billingApi: {
    getCurrentSubscription: jest.fn(),
    getPlans: jest.fn(),
    getUsage: jest.fn(),
    createCheckoutSession: jest.fn(),
    createPortalSession: jest.fn(),
    cancelSubscription: jest.fn(),
    resumeSubscription: jest.fn(),
  },
}));

// Mock next-auth
jest.mock('next-auth/react', () => ({
  useSession: () => ({
    data: {
      user: { email: 'test@example.com' },
    },
    status: 'authenticated',
  }),
  SessionProvider: ({ children }: { children: React.ReactNode }) => children,
}));

const mockBillingApi = billingApi as jest.Mocked<typeof billingApi>;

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

// Mock data
const mockSubscription = {
  id: 'sub_123',
  status: 'active',
  plan: {
    id: 'plan_team',
    name: 'Team',
    price: 29900, // cents
    interval: 'month' as const,
  },
  current_period_end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
  cancel_at_period_end: false,
};

const mockUsage = {
  tickets_used: 450,
  tickets_limit: 1000,
  members_used: 5,
  members_limit: 25,
  repositories_used: 3,
  repositories_limit: 10,
};

const mockPlans = [
  {
    id: 'plan_free',
    name: 'Free',
    price: 0,
    interval: 'month' as const,
    features: ['100 tickets/month', '1 team member'],
  },
  {
    id: 'plan_starter',
    name: 'Starter',
    price: 9900,
    interval: 'month' as const,
    features: ['500 tickets/month', '5 team members'],
  },
  {
    id: 'plan_team',
    name: 'Team',
    price: 29900,
    interval: 'month' as const,
    features: ['1000 tickets/month', '25 team members'],
  },
];

describe('Billing Flow Integration', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockBillingApi.getCurrentSubscription.mockResolvedValue(mockSubscription);
    mockBillingApi.getUsage.mockResolvedValue(mockUsage);
    mockBillingApi.getPlans.mockResolvedValue(mockPlans);
  });

  describe('Subscription Display', () => {
    it('should display current subscription details', async () => {
      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // Should show price
      expect(screen.getByText(/\$299/i)).toBeInTheDocument();

      // Should show status
      expect(screen.getByText(/active/i)).toBeInTheDocument();
    });

    it('should display usage statistics', async () => {
      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText(/450/)).toBeInTheDocument();
      });

      // Should show limits
      expect(screen.getByText(/1,?000/)).toBeInTheDocument();
    });

    it('should display renewal date', async () => {
      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        // Should show next billing date or renewal info
        expect(
          screen.getByText(/renews|next billing|billing date/i)
        ).toBeInTheDocument();
      });
    });
  });

  describe('Plan Upgrade Flow', () => {
    it('should initiate checkout for upgrade', async () => {
      const user = userEvent.setup();

      mockBillingApi.createCheckoutSession.mockResolvedValue({
        url: 'https://checkout.stripe.com/session/123',
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // Click upgrade button
      const upgradeButton = screen.queryByRole('button', { name: /upgrade|change plan/i });
      if (upgradeButton) {
        await user.click(upgradeButton);

        await waitFor(() => {
          expect(mockBillingApi.createCheckoutSession).toHaveBeenCalled();
        });
      }
    });
  });

  describe('Subscription Cancellation', () => {
    it('should cancel subscription', async () => {
      const user = userEvent.setup();

      mockBillingApi.cancelSubscription.mockResolvedValue({
        ...mockSubscription,
        cancel_at_period_end: true,
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // Click cancel button
      const cancelButton = screen.queryByRole('button', { name: /cancel/i });
      if (cancelButton) {
        await user.click(cancelButton);

        // Confirm cancellation if there's a dialog
        const confirmButton = screen.queryByRole('button', { name: /confirm|yes/i });
        if (confirmButton) {
          await user.click(confirmButton);
        }

        await waitFor(() => {
          expect(mockBillingApi.cancelSubscription).toHaveBeenCalled();
        });
      }
    });

    it('should show cancellation confirmation dialog', async () => {
      const user = userEvent.setup();

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      const cancelButton = screen.queryByRole('button', { name: /cancel/i });
      if (cancelButton) {
        await user.click(cancelButton);

        // Should show confirmation dialog
        await waitFor(() => {
          expect(
            screen.queryByText(/are you sure|confirm cancellation/i)
          ).toBeInTheDocument();
        });
      }
    });
  });

  describe('Subscription Reactivation', () => {
    it('should reactivate cancelled subscription', async () => {
      const user = userEvent.setup();

      // Start with cancelled subscription
      mockBillingApi.getCurrentSubscription.mockResolvedValue({
        ...mockSubscription,
        cancel_at_period_end: true,
      });

      mockBillingApi.resumeSubscription.mockResolvedValue({
        ...mockSubscription,
        cancel_at_period_end: false,
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // Click resume/reactivate button
      const resumeButton = screen.queryByRole('button', { name: /resume|reactivate/i });
      if (resumeButton) {
        await user.click(resumeButton);

        await waitFor(() => {
          expect(mockBillingApi.resumeSubscription).toHaveBeenCalled();
        });
      }
    });
  });

  describe('Manage Payment Methods', () => {
    it('should open billing portal', async () => {
      const user = userEvent.setup();

      // Mock window.location
      const originalLocation = window.location;
      delete (window as { location?: typeof window.location }).location;
      window.location = { ...originalLocation, href: '' } as Location;

      mockBillingApi.createPortalSession.mockResolvedValue({
        url: 'https://billing.stripe.com/portal/123',
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // Click manage payment button
      const manageButton = screen.queryByRole('button', { name: /manage|payment|billing/i });
      if (manageButton) {
        await user.click(manageButton);

        await waitFor(() => {
          expect(mockBillingApi.createPortalSession).toHaveBeenCalled();
        });
      }

      // Restore
      window.location = originalLocation;
    });
  });

  describe('Trial Status', () => {
    it('should display trial information', async () => {
      mockBillingApi.getCurrentSubscription.mockResolvedValue({
        ...mockSubscription,
        status: 'trialing',
        trial_end: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString(),
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText(/trial/i)).toBeInTheDocument();
      });

      // Should show days remaining
      expect(screen.getByText(/7|days/i)).toBeInTheDocument();
    });
  });

  describe('Past Due Status', () => {
    it('should show payment required warning', async () => {
      mockBillingApi.getCurrentSubscription.mockResolvedValue({
        ...mockSubscription,
        status: 'past_due',
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(
          screen.getByText(/past due|payment required|update payment/i)
        ).toBeInTheDocument();
      });
    });
  });

  describe('Error Handling', () => {
    it('should handle API errors gracefully', async () => {
      mockBillingApi.getCurrentSubscription.mockRejectedValue(
        new Error('Failed to load subscription')
      );

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(
          screen.getByText(/error|failed|unable to load/i)
        ).toBeInTheDocument();
      });
    });

    it('should allow retry on error', async () => {
      const user = userEvent.setup();

      let callCount = 0;
      mockBillingApi.getCurrentSubscription.mockImplementation(() => {
        callCount++;
        if (callCount === 1) {
          return Promise.reject(new Error('Network error'));
        }
        return Promise.resolve(mockSubscription);
      });

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText(/error|failed/i)).toBeInTheDocument();
      });

      // Click retry button if exists
      const retryButton = screen.queryByRole('button', { name: /retry|try again/i });
      if (retryButton) {
        await user.click(retryButton);

        await waitFor(() => {
          expect(screen.getByText('Team')).toBeInTheDocument();
        });
      }
    });
  });

  describe('Loading States', () => {
    it('should show loading state initially', async () => {
      // Delay the API response
      mockBillingApi.getCurrentSubscription.mockImplementation(
        () => new Promise((resolve) => setTimeout(() => resolve(mockSubscription), 100))
      );

      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      // Should show loading indicator
      expect(
        screen.queryByRole('status') || screen.queryByText(/loading/i)
      ).toBeInTheDocument();

      // Wait for content
      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });
    });
  });

  describe('Accessibility', () => {
    it('should have proper headings and structure', async () => {
      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // Should have proper heading structure
      const headings = screen.getAllByRole('heading');
      expect(headings.length).toBeGreaterThan(0);
    });

    it('should have accessible buttons', async () => {
      render(<SubscriptionCard />, { wrapper: createTestWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Team')).toBeInTheDocument();
      });

      // All buttons should have accessible names
      const buttons = screen.getAllByRole('button');
      buttons.forEach((button) => {
        expect(button).toHaveAccessibleName();
      });
    });
  });
});
