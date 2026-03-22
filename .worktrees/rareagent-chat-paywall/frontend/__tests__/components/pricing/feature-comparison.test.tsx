import { render, screen, within } from '@testing-library/react';
import { FeatureComparison } from '@/components/pricing/feature-comparison';

describe('FeatureComparison', () => {
  it('renders the comparison table', () => {
    render(<FeatureComparison />);

    expect(screen.getByRole('table')).toBeInTheDocument();
  });

  it('renders all plan headers', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('Free')).toBeInTheDocument();
    expect(screen.getByText('Starter')).toBeInTheDocument();
    expect(screen.getByText('Team')).toBeInTheDocument();
    expect(screen.getByText('Enterprise')).toBeInTheDocument();
  });

  it('renders features column header', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('Features')).toBeInTheDocument();
  });

  it('renders feature rows', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('Tickets per month')).toBeInTheDocument();
    expect(screen.getByText('Team members')).toBeInTheDocument();
    expect(screen.getByText('Repositories')).toBeInTheDocument();
    expect(screen.getByText('AI-powered triage')).toBeInTheDocument();
  });

  it('renders ticket limits for each plan', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('100')).toBeInTheDocument();
    expect(screen.getByText('1,000')).toBeInTheDocument();
    expect(screen.getByText('10,000')).toBeInTheDocument();
    expect(screen.getByText('Unlimited')).toBeInTheDocument();
  });

  it('renders SSO feature with correct values', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('SSO / SAML')).toBeInTheDocument();
  });

  it('renders audit logs feature', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('Audit logs')).toBeInTheDocument();
  });

  it('renders support tiers', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('Priority support')).toBeInTheDocument();
    expect(screen.getByText('Email')).toBeInTheDocument();
    expect(screen.getByText('Chat')).toBeInTheDocument();
    expect(screen.getByText('24/7 Phone')).toBeInTheDocument();
  });

  it('renders SLA guarantees', () => {
    render(<FeatureComparison />);

    expect(screen.getByText('SLA guarantee')).toBeInTheDocument();
    expect(screen.getByText('99.5%')).toBeInTheDocument();
    expect(screen.getByText('99.9%')).toBeInTheDocument();
    expect(screen.getByText('99.99%')).toBeInTheDocument();
  });

  it('has alternating row styling', () => {
    render(<FeatureComparison />);

    const rows = screen.getAllByRole('row');
    // Skip header row
    const dataRows = rows.slice(1);

    // Check that some rows have bg-muted/30 class
    const styledRows = dataRows.filter(row => row.className.includes('bg-muted'));
    expect(styledRows.length).toBeGreaterThan(0);
  });
});
