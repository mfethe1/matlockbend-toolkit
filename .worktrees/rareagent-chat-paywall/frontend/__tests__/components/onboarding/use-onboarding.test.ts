/**
 * @jest-environment jsdom
 */
import { renderHook, act, waitFor } from '@testing-library/react';
import { useOnboarding } from '@/components/onboarding/use-onboarding';

const STORAGE_KEY = 'issueflow_onboarding_v1';

// localStorage is mocked in jest.setup.js — we use the jest.fn() APIs
const lsMock = window.localStorage as jest.Mocked<Storage>;

beforeEach(() => {
  lsMock.getItem.mockReset();
  lsMock.setItem.mockReset();
  lsMock.removeItem.mockReset();
  // Default: no stored data (fresh user)
  lsMock.getItem.mockReturnValue(null);
});

describe('useOnboarding', () => {
  it('opens the modal on first visit (no localStorage entry)', async () => {
    lsMock.getItem.mockReturnValue(null);
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.state).not.toBeNull());
    expect(result.current.isOpen).toBe(true);
    expect(result.current.state?.completed).toBe(false);
    expect(result.current.state?.completedSteps).toEqual([]);
  });

  it('does NOT auto-open if user already completed onboarding', async () => {
    lsMock.getItem.mockReturnValue(
      JSON.stringify({ completed: true, completedSteps: ['a', 'b'], firstSeenAt: '2026-01-01T00:00:00.000Z' })
    );
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.state).not.toBeNull());
    expect(result.current.isOpen).toBe(false);
    expect(result.current.state?.completed).toBe(true);
  });

  it('does NOT auto-open if user previously dismissed', async () => {
    lsMock.getItem.mockReturnValue(
      JSON.stringify({
        completed: false,
        completedSteps: [],
        dismissedAt: '2026-01-01T00:00:00.000Z',
        firstSeenAt: '2026-01-01T00:00:00.000Z',
      })
    );
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.state).not.toBeNull());
    expect(result.current.isOpen).toBe(false);
  });

  it('completeStep adds a step id and persists to localStorage', async () => {
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.state).not.toBeNull());

    act(() => {
      result.current.completeStep('explore-dashboard');
    });

    await waitFor(() =>
      expect(result.current.state?.completedSteps).toContain('explore-dashboard')
    );

    // Verify setItem was called with the step included
    const lastCall = lsMock.setItem.mock.calls[lsMock.setItem.mock.calls.length - 1];
    expect(lastCall[0]).toBe(STORAGE_KEY);
    const stored = JSON.parse(lastCall[1]);
    expect(stored.completedSteps).toContain('explore-dashboard');
  });

  it('completeStep is idempotent (no duplicates)', async () => {
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.state).not.toBeNull());

    act(() => {
      result.current.completeStep('explore-dashboard');
      result.current.completeStep('explore-dashboard');
    });

    await waitFor(() =>
      expect(result.current.state?.completedSteps).toContain('explore-dashboard')
    );
    expect(
      result.current.state?.completedSteps.filter((s) => s === 'explore-dashboard').length
    ).toBe(1);
  });

  it('dismiss closes modal and sets dismissedAt in localStorage', async () => {
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.isOpen).toBe(true));

    act(() => { result.current.dismiss(); });

    await waitFor(() => expect(result.current.isOpen).toBe(false));

    const lastCall = lsMock.setItem.mock.calls[lsMock.setItem.mock.calls.length - 1];
    const stored = JSON.parse(lastCall[1]);
    expect(stored.dismissedAt).toBeDefined();
  });

  it('markCompleted sets completed=true and closes modal', async () => {
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.isOpen).toBe(true));

    act(() => { result.current.markCompleted(); });

    await waitFor(() => expect(result.current.isOpen).toBe(false));
    expect(result.current.state?.completed).toBe(true);

    const lastCall = lsMock.setItem.mock.calls[lsMock.setItem.mock.calls.length - 1];
    const stored = JSON.parse(lastCall[1]);
    expect(stored.completed).toBe(true);
  });

  it('reopen sets isOpen to true', async () => {
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.isOpen).toBe(true));

    act(() => { result.current.dismiss(); });
    await waitFor(() => expect(result.current.isOpen).toBe(false));

    act(() => { result.current.reopen(); });
    await waitFor(() => expect(result.current.isOpen).toBe(true));
  });

  it('reset clears localStorage and reopens modal', async () => {
    const { result } = renderHook(() => useOnboarding());
    await waitFor(() => expect(result.current.state).not.toBeNull());

    act(() => { result.current.reset(); });

    await waitFor(() => expect(result.current.isOpen).toBe(true));
    expect(lsMock.removeItem).toHaveBeenCalledWith(STORAGE_KEY);
  });
});
