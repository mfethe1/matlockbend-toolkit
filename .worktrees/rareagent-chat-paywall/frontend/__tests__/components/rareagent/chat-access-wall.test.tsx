import { screen } from '@testing-library/react';
import { render } from '@/__tests__/utils/test-utils';
import { ChatAccessWall } from '@/components/rareagent/chat-access-wall';

jest.mock('next-auth/react', () => ({
  useSession: jest.fn(),
  SessionProvider: ({ children }: { children: React.ReactNode }) => children,
}));

jest.mock('@tanstack/react-query', () => {
  const actual = jest.requireActual('@tanstack/react-query');
  return {
    ...actual,
    useQuery: jest.fn(),
  };
});

const { useSession } = jest.requireMock('next-auth/react');
const { useQuery } = jest.requireMock('@tanstack/react-query');

describe('ChatAccessWall', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('shows login/register CTAs to anonymous visitors and keeps the daily brief public', () => {
    useSession.mockReturnValue({ data: null, status: 'unauthenticated' });
    useQuery.mockReturnValue({ data: null });

    render(<ChatAccessWall />);

    expect(screen.getByText(/chat requires an account and paid access/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /sign in/i })).toHaveAttribute('href', expect.stringContaining('/login?callbackUrl='));
    expect(screen.getByRole('link', { name: /create account/i })).toHaveAttribute('href', expect.stringContaining('/register?callbackUrl='));
    expect(screen.getByText(/today’s brief/i)).toBeInTheDocument();
  });

  it('shows upgrade CTA to authenticated users without a subscription', () => {
    useSession.mockReturnValue({
      data: { user: { email: 'paid-test@example.com' } },
      status: 'authenticated',
    });
    useQuery.mockReturnValue({ data: null });

    render(<ChatAccessWall />);

    expect(screen.getByText(/needs an active plan to use chat/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /upgrade to unlock chat/i })).toHaveAttribute('href', '/dashboard/billing');
  });

  it('shows unlocked state for entitled users', () => {
    useSession.mockReturnValue({
      data: { user: { email: 'subscribed@example.com' } },
      status: 'authenticated',
    });
    useQuery.mockReturnValue({
      data: {
        id: 'sub_123',
        plan_id: 'pro',
        plan_name: 'Pro',
        status: 'active',
        current_period_start: '2026-03-01T00:00:00.000Z',
        current_period_end: '2026-04-01T00:00:00.000Z',
        cancel_at_period_end: false,
      },
    });

    render(<ChatAccessWall />);

    expect(screen.getByText(/access unlocked/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /open dashboard/i })).toHaveAttribute('href', '/dashboard');
  });
});
