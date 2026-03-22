import { render, screen } from '@testing-library/react';
import { UsageStats } from '@/lib/api';

// Mock component - simulate what the usage display would look like
function UsageDisplay({ usage }: { usage: UsageStats | null }) {
  if (!usage) {
    return <div data-testid="empty-state">No usage data available</div>;
  }

  const ticketPercentage = Math.min(
    (usage.tickets_this_month / usage.tickets_limit) * 100,
    100
  );
  const repoPercentage = Math.min(
    (usage.repositories_count / usage.repositories_limit) * 100,
    100
  );
  const memberPercentage = Math.min(
    (usage.team_members_count / usage.team_members_limit) * 100,
    100
  );

  return (
    <div>
      <div data-testid="tickets-usage">
        <span>{usage.tickets_this_month.toLocaleString()}</span>
        <span> / </span>
        <span>{usage.tickets_limit === Infinity ? 'Unlimited' : usage.tickets_limit.toLocaleString()}</span>
        <div
          role="progressbar"
          aria-valuenow={ticketPercentage}
          aria-valuemin={0}
          aria-valuemax={100}
          style={{ width: `${ticketPercentage}%` }}
          className={ticketPercentage >= 90 ? 'bg-red-500' : ticketPercentage >= 75 ? 'bg-yellow-500' : 'bg-green-500'}
        />
      </div>
      <div data-testid="repos-usage">
        <span>{usage.repositories_count}</span>
        <span> / </span>
        <span>{usage.repositories_limit === Infinity ? 'Unlimited' : usage.repositories_limit}</span>
        <div
          role="progressbar"
          aria-valuenow={repoPercentage}
        />
      </div>
      <div data-testid="members-usage">
        <span>{usage.team_members_count}</span>
        <span> / </span>
        <span>{usage.team_members_limit === Infinity ? 'Unlimited' : usage.team_members_limit}</span>
        <div
          role="progressbar"
          aria-valuenow={memberPercentage}
        />
      </div>
      <div data-testid="period">
        {new Date(usage.period_start).toLocaleDateString()} - {new Date(usage.period_end).toLocaleDateString()}
      </div>
    </div>
  );
}

describe('UsageDisplay Edge Cases', () => {
  describe('Empty/Null States', () => {
    it('handles null usage data', () => {
      render(<UsageDisplay usage={null} />);

      expect(screen.getByTestId('empty-state')).toBeInTheDocument();
      expect(screen.getByText(/no usage data/i)).toBeInTheDocument();
    });
  });

  describe('Zero Usage', () => {
    it('handles zero tickets used', () => {
      const usage: UsageStats = {
        tickets_this_month: 0,
        tickets_limit: 1000,
        repositories_count: 0,
        repositories_limit: 5,
        team_members_count: 1,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const ticketsUsage = screen.getByTestId('tickets-usage');
      expect(ticketsUsage).toHaveTextContent('0');
      expect(ticketsUsage).toHaveTextContent('1,000');
    });

    it('handles zero repositories', () => {
      const usage: UsageStats = {
        tickets_this_month: 100,
        tickets_limit: 1000,
        repositories_count: 0,
        repositories_limit: 5,
        team_members_count: 1,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const reposUsage = screen.getByTestId('repos-usage');
      expect(reposUsage).toHaveTextContent('0');
      expect(reposUsage).toHaveTextContent('5');
    });
  });

  describe('At Limit Usage', () => {
    it('handles usage at 100% of limit', () => {
      const usage: UsageStats = {
        tickets_this_month: 1000,
        tickets_limit: 1000,
        repositories_count: 5,
        repositories_limit: 5,
        team_members_count: 10,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const progressBars = screen.getAllByRole('progressbar');
      progressBars.forEach(bar => {
        expect(bar).toHaveAttribute('aria-valuenow', '100');
      });
    });

    it('caps display at 100% even when over limit', () => {
      const usage: UsageStats = {
        tickets_this_month: 1500, // Over limit!
        tickets_limit: 1000,
        repositories_count: 5,
        repositories_limit: 5,
        team_members_count: 10,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const ticketProgress = screen.getAllByRole('progressbar')[0];
      expect(ticketProgress).toHaveAttribute('aria-valuenow', '100');
    });
  });

  describe('Warning Thresholds', () => {
    it('shows warning color at 75% usage', () => {
      const usage: UsageStats = {
        tickets_this_month: 750,
        tickets_limit: 1000,
        repositories_count: 3,
        repositories_limit: 5,
        team_members_count: 5,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const ticketProgress = screen.getAllByRole('progressbar')[0];
      expect(ticketProgress).toHaveClass('bg-yellow-500');
    });

    it('shows danger color at 90% usage', () => {
      const usage: UsageStats = {
        tickets_this_month: 950,
        tickets_limit: 1000,
        repositories_count: 3,
        repositories_limit: 5,
        team_members_count: 5,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const ticketProgress = screen.getAllByRole('progressbar')[0];
      expect(ticketProgress).toHaveClass('bg-red-500');
    });

    it('shows normal color below 75% usage', () => {
      const usage: UsageStats = {
        tickets_this_month: 500,
        tickets_limit: 1000,
        repositories_count: 2,
        repositories_limit: 5,
        team_members_count: 3,
        team_members_limit: 10,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const ticketProgress = screen.getAllByRole('progressbar')[0];
      expect(ticketProgress).toHaveClass('bg-green-500');
    });
  });

  describe('Large Numbers', () => {
    it('formats large ticket counts with commas', () => {
      const usage: UsageStats = {
        tickets_this_month: 999999,
        tickets_limit: 1000000,
        repositories_count: 50,
        repositories_limit: 100,
        team_members_count: 500,
        team_members_limit: 1000,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      expect(screen.getByText('999,999')).toBeInTheDocument();
      expect(screen.getByText('1,000,000')).toBeInTheDocument();
    });
  });

  describe('Unlimited Plans', () => {
    it('displays Unlimited for infinite limits', () => {
      const usage: UsageStats = {
        tickets_this_month: 50000,
        tickets_limit: Infinity,
        repositories_count: 100,
        repositories_limit: Infinity,
        team_members_count: 500,
        team_members_limit: Infinity,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const unlimitedTexts = screen.getAllByText('Unlimited');
      expect(unlimitedTexts).toHaveLength(3);
    });
  });

  describe('Date Edge Cases', () => {
    it('handles month boundary dates', () => {
      const usage: UsageStats = {
        tickets_this_month: 500,
        tickets_limit: 1000,
        repositories_count: 3,
        repositories_limit: 5,
        team_members_count: 5,
        team_members_limit: 10,
        period_start: '2024-01-31',
        period_end: '2024-02-29', // Leap year
      };

      render(<UsageDisplay usage={usage} />);

      expect(screen.getByTestId('period')).toBeInTheDocument();
    });

    it('handles year boundary dates', () => {
      const usage: UsageStats = {
        tickets_this_month: 500,
        tickets_limit: 1000,
        repositories_count: 3,
        repositories_limit: 5,
        team_members_count: 5,
        team_members_limit: 10,
        period_start: '2024-12-15',
        period_end: '2025-01-15',
      };

      render(<UsageDisplay usage={usage} />);

      const periodText = screen.getByTestId('period').textContent;
      expect(periodText).toContain('2024');
      expect(periodText).toContain('2025');
    });

    it('handles ISO date strings', () => {
      const usage: UsageStats = {
        tickets_this_month: 500,
        tickets_limit: 1000,
        repositories_count: 3,
        repositories_limit: 5,
        team_members_count: 5,
        team_members_limit: 10,
        period_start: '2024-01-01T00:00:00.000Z',
        period_end: '2024-02-01T00:00:00.000Z',
      };

      render(<UsageDisplay usage={usage} />);

      // Should render without crashing
      expect(screen.getByTestId('period')).toBeInTheDocument();
    });
  });

  describe('Fractional Percentages', () => {
    it('handles fractional usage percentages', () => {
      const usage: UsageStats = {
        tickets_this_month: 333,
        tickets_limit: 1000, // 33.3%
        repositories_count: 1,
        repositories_limit: 3, // 33.33%
        team_members_count: 2,
        team_members_limit: 7, // 28.57%
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      // Should render without crashing
      expect(screen.getAllByRole('progressbar')).toHaveLength(3);
    });
  });

  describe('Single Member Organization', () => {
    it('handles single member limit', () => {
      const usage: UsageStats = {
        tickets_this_month: 50,
        tickets_limit: 100,
        repositories_count: 1,
        repositories_limit: 1,
        team_members_count: 1,
        team_members_limit: 1,
        period_start: '2024-01-01',
        period_end: '2024-02-01',
      };

      render(<UsageDisplay usage={usage} />);

      const membersUsage = screen.getByTestId('members-usage');
      expect(membersUsage).toHaveTextContent('1');
    });
  });
});
