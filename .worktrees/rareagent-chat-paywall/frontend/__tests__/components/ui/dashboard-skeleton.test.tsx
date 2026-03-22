/**
 * @jest-environment jsdom
 */
import React from 'react';
import { render, screen } from '@testing-library/react';
import { DashboardSkeleton } from '@/components/ui/dashboard-skeleton';

describe('DashboardSkeleton', () => {
  it('renders with aria-busy and aria-label for screen readers', () => {
    render(<DashboardSkeleton />);
    const container = screen.getByLabelText('Loading dashboard…');
    expect(container).toHaveAttribute('aria-busy', 'true');
  });

  it('renders 4 stat card skeletons', () => {
    const { container } = render(<DashboardSkeleton />);
    // Each card has a CardHeader and CardContent — count via grid children
    const grid = container.querySelector('.grid');
    expect(grid?.children.length).toBeGreaterThanOrEqual(4);
  });
});
