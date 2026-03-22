import { render, screen } from '@testing-library/react';
import { HTMLAttributes, ReactNode } from 'react';
import HomePage from '@/app/(marketing)/page';

// Mock the components that use client-side features
jest.mock('@/components/ui/badge', () => ({
  Badge: ({ children, ...props }: HTMLAttributes<HTMLSpanElement> & { children?: ReactNode }) => (
    <span {...props}>{children}</span>
  ),
}));

describe('Landing Page', () => {
  it('renders hero section with main heading', () => {
    render(<HomePage />);

    expect(screen.getByText(/stop managing tickets/i)).toBeInTheDocument();
    expect(screen.getByText(/start shipping features/i)).toBeInTheDocument();
  });

  it('renders value proposition', () => {
    render(<HomePage />);

    expect(screen.getByText(/jiraflow uses ai to automatically triage/i)).toBeInTheDocument();
  });

  it('renders primary CTA buttons', () => {
    render(<HomePage />);

    const startFreeButtons = screen.getAllByRole('link', { name: /start free/i });
    expect(startFreeButtons.length).toBeGreaterThan(0);
  });

  it('renders feature section', () => {
    render(<HomePage />);

    expect(screen.getByText(/ai-powered triage/i)).toBeInTheDocument();
    expect(screen.getByText(/instant automation/i)).toBeInTheDocument();
    expect(screen.getByText(/smart analytics/i)).toBeInTheDocument();
    expect(screen.getByText(/git integration/i)).toBeInTheDocument();
    expect(screen.getByText(/enterprise security/i)).toBeInTheDocument();
    expect(screen.getByText(/team collaboration/i)).toBeInTheDocument();
  });

  it('renders stats section', () => {
    render(<HomePage />);

    expect(screen.getByText(/10,000\+/i)).toBeInTheDocument();
    expect(screen.getByText(/5m\+/i)).toBeInTheDocument();
    expect(screen.getByText(/80%/i)).toBeInTheDocument();
    expect(screen.getByText(/99\.9%/i)).toBeInTheDocument();
  });

  it('renders testimonials section', () => {
    render(<HomePage />);

    expect(screen.getByText(/loved by engineering teams/i)).toBeInTheDocument();
    expect(screen.getByText(/sarah chen/i)).toBeInTheDocument();
  });

  it('renders social proof logos', () => {
    render(<HomePage />);

    expect(screen.getByText(/trusted by engineering teams at/i)).toBeInTheDocument();
  });

  it('renders final CTA section', () => {
    render(<HomePage />);

    expect(screen.getByText(/ready to automate your jira workflow/i)).toBeInTheDocument();
    expect(screen.getByText(/14-day free trial/i)).toBeInTheDocument();
    expect(screen.getByText(/no credit card required/i)).toBeInTheDocument();
  });

  it('renders View Pricing link', () => {
    render(<HomePage />);

    const pricingLinks = screen.getAllByRole('link', { name: /pricing/i });
    expect(pricingLinks.length).toBeGreaterThan(0);
  });
});
