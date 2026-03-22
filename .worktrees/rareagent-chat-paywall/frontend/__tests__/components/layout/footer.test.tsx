import { render, screen } from '@testing-library/react';
import { Footer } from '@/components/layout/footer';

describe('Footer', () => {
  it('renders the logo', () => {
    render(<Footer />);

    expect(screen.getByText('JiraFlow')).toBeInTheDocument();
  });

  it('renders tagline', () => {
    render(<Footer />);

    expect(screen.getByText(/ai-powered jira automation/i)).toBeInTheDocument();
  });

  it('renders product links', () => {
    render(<Footer />);

    expect(screen.getByRole('link', { name: /features/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /pricing/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /integrations/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /changelog/i })).toBeInTheDocument();
  });

  it('renders company links', () => {
    render(<Footer />);

    expect(screen.getByRole('link', { name: /about/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /blog/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /careers/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /contact/i })).toBeInTheDocument();
  });

  it('renders resources links', () => {
    render(<Footer />);

    expect(screen.getByRole('link', { name: /documentation/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /api reference/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /guides/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /support/i })).toBeInTheDocument();
  });

  it('renders legal links', () => {
    render(<Footer />);

    expect(screen.getByRole('link', { name: /privacy policy/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /terms of service/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /security/i })).toBeInTheDocument();
  });

  it('renders social media links', () => {
    render(<Footer />);

    const socialLinks = screen.getAllByRole('link').filter(link =>
      link.getAttribute('href')?.includes('twitter') ||
      link.getAttribute('href')?.includes('github') ||
      link.getAttribute('href')?.includes('linkedin')
    );

    expect(socialLinks.length).toBe(3);
  });

  it('social links open in new tab', () => {
    render(<Footer />);

    const socialLinks = screen.getAllByRole('link').filter(link =>
      link.getAttribute('href')?.includes('twitter')
    );

    socialLinks.forEach(link => {
      expect(link).toHaveAttribute('target', '_blank');
      expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    });
  });

  it('renders copyright notice', () => {
    render(<Footer />);

    const currentYear = new Date().getFullYear();
    expect(screen.getByText(new RegExp(`${currentYear}.*jiraflow`, 'i'))).toBeInTheDocument();
  });

  it('renders footer message', () => {
    render(<Footer />);

    expect(screen.getByText(/made with care/i)).toBeInTheDocument();
  });

  it('renders section headings', () => {
    render(<Footer />);

    expect(screen.getByText('Product')).toBeInTheDocument();
    expect(screen.getByText('Company')).toBeInTheDocument();
    expect(screen.getByText('Resources')).toBeInTheDocument();
    expect(screen.getByText('Legal')).toBeInTheDocument();
  });
});
