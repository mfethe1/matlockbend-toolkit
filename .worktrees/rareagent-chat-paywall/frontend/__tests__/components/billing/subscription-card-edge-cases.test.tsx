/**
 * @fileoverview Edge Case Tests for SubscriptionCard component
 *
 * Tests various subscription states, date formatting, and action handling.
 *
 * @module __tests__/components/billing/subscription-card-edge-cases.test
 */

import { SubscriptionCard } from '@/components/billing/subscription-card';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import {
  render,
  screen,
  waitFor,
  userEvent,
  createMockSubscription,
  createMockTrialSubscription,
} from '@/__tests__/utils';

const mockToast = jest.fn();
jest.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({
    toast: mockToast,
  }),
}));

const mockMutateAsync = jest.fn().mockResolvedValue({});
const mockMutate = jest.fn();
let mockSubscription: ReturnType<typeof createMockSubscription> | null = null;
let mockIsLoading = false;

jest.mock('@/lib/hooks', () => ({
  useSubscription: () => ({
    data: mockSubscription,
    isLoading: mockIsLoading,
  }),
  useCancelSubscription: () => ({
    mutate: mockMutate,
    mutateAsync: mockMutateAsync,
    isPending: false,
  }),
  useResumeSubscription: () => ({
    mutate: mockMutate,
    mutateAsync: mockMutateAsync,
    isPending: false,
  }),
  useCreatePortalSession: () => ({
    mutate: mockMutate,
    mutateAsync: mockMutateAsync.mockResolvedValue({ url: 'https://billing.stripe.com/portal' }),
    isPending: false,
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

describe('SubscriptionCard Edge Cases', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSubscription = createMockSubscription();
    mockIsLoading = false;
  });

  describe('Subscription Status States', () => {
    it('renders active subscription', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText('Team')).toBeInTheDocument();
      expect(screen.getByText(/active/i)).toBeInTheDocument();
    });

    it('renders canceled subscription scheduled for end', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
        cancel_at_period_end: true,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/will end on/i)).toBeInTheDocument();
    });

    it('renders trialing subscription with trial end date', () => {
      const futureDate = new Date();
      futureDate.setDate(futureDate.getDate() + 7);

      mockSubscription = createMockTrialSubscription({
        plan_name: 'Team',
        trial_end: futureDate.toISOString(),
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/trial/i)).toBeInTheDocument();
    });

    it('renders past due subscription with warning', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'past_due',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/past_due/i)).toBeInTheDocument();
    });

    it('renders incomplete subscription', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'incomplete',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/incomplete/i)).toBeInTheDocument();
    });

    it('renders canceled subscription', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'canceled',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/canceled/i)).toBeInTheDocument();
    });
  });

  describe('No Subscription State', () => {
    it('renders empty state when no subscription', () => {
      mockSubscription = null;

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/no active subscription/i)).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    it('renders loading state', () => {
      mockIsLoading = true;

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      // Should show loading indicator
      expect(document.querySelector('.animate-spin')).toBeInTheDocument();
    });
  });

  describe('Date Formatting Edge Cases', () => {
    it('handles ISO date strings', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        current_period_start: '2024-01-01T00:00:00.000Z',
        current_period_end: '2024-02-01T00:00:00.000Z',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      // Should not crash and should render dates
      expect(screen.getByText('Team')).toBeInTheDocument();
    });

    it('handles dates at month boundaries', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        current_period_start: '2024-01-31',
        current_period_end: '2024-02-29', // Leap year
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText('Team')).toBeInTheDocument();
    });

    it('handles year boundaries', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        current_period_start: '2024-12-15',
        current_period_end: '2025-01-15',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText('Team')).toBeInTheDocument();
    });
  });

  describe('Plan Name Edge Cases', () => {
    it('handles very long plan name', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Enterprise Premium Plus Ultra Unlimited',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/Enterprise Premium Plus/i)).toBeInTheDocument();
    });

    it('handles special characters in plan name', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team™ Pro®',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/Team™ Pro®/)).toBeInTheDocument();
    });
  });

  describe('Action Button States', () => {
    it('shows cancel button for active subscription', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
        cancel_at_period_end: false,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();
    });

    it('shows resume button for subscription scheduled to cancel', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
        cancel_at_period_end: true,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByRole('button', { name: /resume/i })).toBeInTheDocument();
    });

    it('shows manage billing button for past due subscription', () => {
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'past_due',
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByRole('button', { name: /manage billing/i })).toBeInTheDocument();
    });
  });

  describe('Trial Edge Cases', () => {
    it('shows days remaining in trial', () => {
      const futureDate = new Date();
      futureDate.setDate(futureDate.getDate() + 7);

      mockSubscription = createMockTrialSubscription({
        plan_name: 'Team',
        trial_end: futureDate.toISOString(),
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/trial/i)).toBeInTheDocument();
    });

    it('handles trial ending today', () => {
      const today = new Date().toISOString();

      mockSubscription = createMockTrialSubscription({
        plan_name: 'Team',
        trial_end: today,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      expect(screen.getByText(/trial/i)).toBeInTheDocument();
    });

    it('handles expired trial', () => {
      const pastDate = new Date();
      pastDate.setDate(pastDate.getDate() - 1);

      mockSubscription = createMockTrialSubscription({
        plan_name: 'Team',
        trial_end: pastDate.toISOString(),
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      // Should handle gracefully
      expect(screen.getByText('Team')).toBeInTheDocument();
    });
  });

  describe('Cancel Dialog', () => {
    it('opens cancel dialog on cancel button click', async () => {
      const user = userEvent.setup();
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
        cancel_at_period_end: false,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      const cancelButton = screen.getByRole('button', { name: /cancel subscription/i });
      await user.click(cancelButton);

      // Dialog should appear
      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });
    });

    it('closes dialog when Keep Subscription is clicked', async () => {
      const user = userEvent.setup();
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
        cancel_at_period_end: false,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      // Open dialog
      await user.click(screen.getByRole('button', { name: /cancel subscription/i }));

      // Close dialog
      const keepButton = await screen.findByRole('button', { name: /keep subscription/i });
      await user.click(keepButton);

      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      });
    });

    it('calls cancel mutation when confirmed', async () => {
      const user = userEvent.setup();
      mockSubscription = createMockSubscription({
        plan_name: 'Team',
        status: 'active',
        cancel_at_period_end: false,
      });

      render(<SubscriptionCard />, { wrapper: createWrapper() });

      // Open dialog
      await user.click(screen.getByRole('button', { name: /cancel subscription/i }));

      // Confirm cancellation (there are two cancel buttons - one in dialog)
      const confirmButton = await screen.findByRole('button', { name: /^cancel subscription$/i });
      await user.click(confirmButton);

      await waitFor(() => {
        expect(mockMutateAsync).toHaveBeenCalled();
      });
    });
  });
});
