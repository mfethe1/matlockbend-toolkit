import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ButtonHTMLAttributes } from 'react';
import { PricingToggle } from '@/components/pricing/pricing-toggle';

interface MockSwitchProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  checked?: boolean;
  onCheckedChange?: (checked: boolean) => void;
}

// Mock the Switch component
jest.mock('@/components/ui/switch', () => ({
  Switch: ({ checked, onCheckedChange, ...props }: MockSwitchProps) => (
    <button
      role="switch"
      aria-checked={checked}
      onClick={() => onCheckedChange?.(!checked)}
      data-testid="pricing-switch"
      {...props}
    >
      Toggle
    </button>
  ),
}));

describe('PricingToggle', () => {
  it('renders monthly and yearly labels', () => {
    render(<PricingToggle isYearly={false} onToggle={jest.fn()} />);

    expect(screen.getByText('Monthly')).toBeInTheDocument();
    expect(screen.getByText('Yearly')).toBeInTheDocument();
  });

  it('shows monthly as active when isYearly is false', () => {
    render(<PricingToggle isYearly={false} onToggle={jest.fn()} />);

    const monthly = screen.getByText('Monthly');
    const yearly = screen.getByText('Yearly');

    expect(monthly).toHaveClass('text-foreground');
    expect(yearly).toHaveClass('text-muted-foreground');
  });

  it('shows yearly as active when isYearly is true', () => {
    render(<PricingToggle isYearly={true} onToggle={jest.fn()} />);

    const monthly = screen.getByText('Monthly');
    const yearly = screen.getByText('Yearly');

    expect(monthly).toHaveClass('text-muted-foreground');
    expect(yearly).toHaveClass('text-foreground');
  });

  it('shows savings badge when yearly is selected', () => {
    render(<PricingToggle isYearly={true} onToggle={jest.fn()} />);

    expect(screen.getByText(/save 20%/i)).toBeInTheDocument();
  });

  it('does not show savings badge when monthly is selected', () => {
    render(<PricingToggle isYearly={false} onToggle={jest.fn()} />);

    expect(screen.queryByText(/save/i)).not.toBeInTheDocument();
  });

  it('uses custom savings percentage', () => {
    render(<PricingToggle isYearly={true} onToggle={jest.fn()} savings={25} />);

    expect(screen.getByText(/save 25%/i)).toBeInTheDocument();
  });

  it('calls onToggle when switch is clicked', async () => {
    const user = userEvent.setup();
    const handleToggle = jest.fn();

    render(<PricingToggle isYearly={false} onToggle={handleToggle} />);

    await user.click(screen.getByTestId('pricing-switch'));

    expect(handleToggle).toHaveBeenCalledWith(true);
  });

  it('toggles from yearly to monthly', async () => {
    const user = userEvent.setup();
    const handleToggle = jest.fn();

    render(<PricingToggle isYearly={true} onToggle={handleToggle} />);

    await user.click(screen.getByTestId('pricing-switch'));

    expect(handleToggle).toHaveBeenCalledWith(false);
  });
});
