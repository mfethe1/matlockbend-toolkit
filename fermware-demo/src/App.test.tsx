import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import App, { buildDemoRequestHref, buildScheduleCallHref, formatElapsedTime } from './App';

describe('FermWare demo app', () => {
  it('shows the primary demo request CTA in the header', () => {
    render(<App />);

    // There are multiple "request a demo" links on the page; assert the header CTA exists.
    const cta = screen.getByRole('link', { name: /^request a demo$/i });
    expect(cta).toBeInTheDocument();
    expect(cta).toHaveAttribute('href', expect.stringContaining('mailto:michael.fethe@protelynx.ai'));
    expect(cta).toHaveAttribute('href', expect.stringContaining('subject=FermWare%20Demo%20Request'));
    expect(cta).toHaveAttribute('href', expect.stringContaining('body='));

    const schedule = screen.getByRole('link', { name: /^schedule a call$/i });
    expect(schedule).toBeInTheDocument();
    // Default is a placeholder; can be overridden via VITE_CALCOM_URL.
    expect(schedule).toHaveAttribute('href', 'https://cal.com/');
  });

  it('builds a demo mailto link for an arbitrary email', () => {
    const href = buildDemoRequestHref('sales@example.com');
    expect(href).toContain('mailto:sales@example.com');
    expect(href).toContain('subject=FermWare%20Demo%20Request');
    expect(href).toContain('body=');
  });

  it('supports a schedule-a-call link (configurable via VITE_CALCOM_URL)', () => {
    const href = buildScheduleCallHref('https://cal.com/protelynx/fermware-intro');
    expect(href).toBe('https://cal.com/protelynx/fermware-intro');
  });

  it('formats elapsed time without ever rendering H:60', () => {
    expect(formatElapsedTime(1)).toBe('1:00');
    expect(formatElapsedTime(1.5)).toBe('1:30');

    // rounding edge case: 1.999h should round to 2:00, not 1:60
    expect(formatElapsedTime(1.999)).toBe('2:00');
  });
});
