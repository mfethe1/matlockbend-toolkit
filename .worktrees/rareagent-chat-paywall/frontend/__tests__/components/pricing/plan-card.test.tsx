import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PlanCard } from '@/components/pricing/plan-card';

describe('PlanCard', () => {
  const defaultProps = {
    name: 'Starter',
    description: 'For growing teams',
    price: 99 as number | 'Custom',
    interval: 'month' as const,
    features: [
      { text: '1,000 tickets/month', included: true },
      { text: '5 team members', included: true },
      { text: 'SSO support', included: false },
    ],
  };

  it('renders plan name and description', () => {
    render(<PlanCard {...defaultProps} />);

    expect(screen.getByText('Starter')).toBeInTheDocument();
    expect(screen.getByText('For growing teams')).toBeInTheDocument();
  });

  it('renders price with interval', () => {
    render(<PlanCard {...defaultProps} />);

    expect(screen.getByText('$99')).toBeInTheDocument();
    expect(screen.getByText('/mo')).toBeInTheDocument();
  });

  it('renders yearly interval correctly', () => {
    render(<PlanCard {...defaultProps} interval="year" />);

    expect(screen.getByText('/yr')).toBeInTheDocument();
  });

  it('renders custom price', () => {
    render(<PlanCard {...defaultProps} price="Custom" />);

    expect(screen.getByText('Custom')).toBeInTheDocument();
  });

  it('renders included features with checkmark', () => {
    render(<PlanCard {...defaultProps} />);

    expect(screen.getByText('1,000 tickets/month')).toBeInTheDocument();
    expect(screen.getByText('5 team members')).toBeInTheDocument();
  });

  it('renders excluded features with strikethrough', () => {
    render(<PlanCard {...defaultProps} />);

    const excludedFeature = screen.getByText('SSO support');
    expect(excludedFeature).toHaveClass('line-through');
  });

  it('shows popular badge when isPopular is true', () => {
    render(<PlanCard {...defaultProps} isPopular />);

    expect(screen.getByText('Most Popular')).toBeInTheDocument();
  });

  it('shows current plan button when isCurrentPlan is true', () => {
    render(<PlanCard {...defaultProps} isCurrentPlan />);

    const button = screen.getByRole('button', { name: /current plan/i });
    expect(button).toBeDisabled();
  });

  it('renders custom CTA text', () => {
    render(<PlanCard {...defaultProps} ctaText="Upgrade Now" />);

    expect(screen.getByRole('link', { name: /upgrade now/i })).toBeInTheDocument();
  });

  it('renders link to ctaLink', () => {
    render(<PlanCard {...defaultProps} ctaLink="/register?plan=starter" />);

    const link = screen.getByRole('link', { name: /get started/i });
    expect(link).toHaveAttribute('href', '/register?plan=starter');
  });

  it('calls onSelect when button is clicked', async () => {
    const user = userEvent.setup();
    const handleSelect = jest.fn();

    render(<PlanCard {...defaultProps} onSelect={handleSelect} />);

    await user.click(screen.getByRole('button', { name: /get started/i }));
    expect(handleSelect).toHaveBeenCalledTimes(1);
  });
});
