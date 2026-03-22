import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HTMLAttributes, ReactNode, ButtonHTMLAttributes } from 'react';
import PricingPage from '@/app/(marketing)/pricing/page';

// Mock the components
jest.mock('@/components/ui/badge', () => ({
  Badge: ({ children, ...props }: HTMLAttributes<HTMLSpanElement> & { children?: ReactNode }) => (
    <span {...props}>{children}</span>
  ),
}));

interface MockSwitchProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  checked?: boolean;
  onCheckedChange?: (checked: boolean) => void;
}

jest.mock('@/components/ui/switch', () => ({
  Switch: ({ checked, onCheckedChange, ...props }: MockSwitchProps) => (
    <button
      role="switch"
      aria-checked={checked}
      onClick={() => onCheckedChange?.(!checked)}
      {...props}
    >
      Toggle
    </button>
  ),
}));

describe('Pricing Page', () => {
  it('renders pricing page heading', () => {
    render(<PricingPage />);

    expect(screen.getByText(/simple, transparent pricing/i)).toBeInTheDocument();
  });

  it('renders all plan cards', () => {
    render(<PricingPage />);

    expect(screen.getByText('Free')).toBeInTheDocument();
    expect(screen.getByText('Starter')).toBeInTheDocument();
    expect(screen.getByText('Team')).toBeInTheDocument();
    expect(screen.getByText('Enterprise')).toBeInTheDocument();
  });

  it('displays plan prices', () => {
    render(<PricingPage />);

    expect(screen.getByText('$0')).toBeInTheDocument();
    expect(screen.getByText('$99')).toBeInTheDocument();
    expect(screen.getByText('$299')).toBeInTheDocument();
    expect(screen.getByText('Custom')).toBeInTheDocument();
  });

  it('shows most popular badge on Team plan', () => {
    render(<PricingPage />);

    expect(screen.getByText(/most popular/i)).toBeInTheDocument();
  });

  it('renders billing toggle', () => {
    render(<PricingPage />);

    expect(screen.getByText('Monthly')).toBeInTheDocument();
    expect(screen.getByText('Yearly')).toBeInTheDocument();
  });

  it('toggles between monthly and yearly pricing', async () => {
    const user = userEvent.setup();
    render(<PricingPage />);

    const toggle = screen.getByRole('switch');
    await user.click(toggle);

    // After toggle, yearly prices should show discount
    expect(screen.getByText(/save 20%/i)).toBeInTheDocument();
  });

  it('renders feature comparison section', () => {
    render(<PricingPage />);

    expect(screen.getByText(/compare all features/i)).toBeInTheDocument();
    expect(screen.getByText(/tickets per month/i)).toBeInTheDocument();
    expect(screen.getByText(/team members/i)).toBeInTheDocument();
  });

  it('renders FAQ section', () => {
    render(<PricingPage />);

    expect(screen.getByText(/frequently asked questions/i)).toBeInTheDocument();
    expect(screen.getByText(/can i change plans at any time/i)).toBeInTheDocument();
    expect(screen.getByText(/what happens when i exceed my ticket limit/i)).toBeInTheDocument();
  });

  it('renders CTA section at bottom', () => {
    render(<PricingPage />);

    expect(screen.getByText(/still have questions/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /talk to sales/i })).toBeInTheDocument();
  });

  it('renders correct CTA text for each plan', () => {
    render(<PricingPage />);

    expect(screen.getByRole('link', { name: /get started free/i })).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: /start free trial/i }).length).toBe(2);
    expect(screen.getByRole('link', { name: /contact sales/i })).toBeInTheDocument();
  });
});
