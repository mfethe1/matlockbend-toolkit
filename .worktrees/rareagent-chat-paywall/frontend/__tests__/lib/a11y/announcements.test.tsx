/**
 * @fileoverview Tests for screen reader announcement utilities
 */

import React from 'react';
import { render, screen, act, waitFor } from '@testing-library/react';
import { renderHook } from '@testing-library/react';
import {
  announce,
  announceError,
  announceSuccess,
  clearAnnouncements,
  useAnnouncer,
  useLoadingAnnouncement,
  useListCountAnnouncement,
  useFormErrorAnnouncement,
  useLiveRegion,
  useDebouncedAnnounce,
  AnnouncerProvider,
  useAnnouncerContext,
} from '@/lib/a11y/announcements';

describe('announce', () => {
  beforeEach(() => {
    // Clean up any existing live regions
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should create live regions on first announce', () => {
    announce('Test message');

    expect(document.getElementById('a11y-announcer')).toBeInTheDocument();
    expect(document.getElementById('a11y-announcer-polite')).toBeInTheDocument();
    expect(document.getElementById('a11y-announcer-assertive')).toBeInTheDocument();
  });

  it('should announce polite message', async () => {
    announce('Polite message');

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('Polite message');
    });
  });

  it('should announce assertive message', async () => {
    announce('Assertive message', { politeness: 'assertive' });

    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion).toHaveTextContent('Assertive message');
    });
  });

  it('should accept politeness as shorthand', async () => {
    announce('Error message', 'assertive');

    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion).toHaveTextContent('Error message');
    });
  });

  it('should delay announcement when delay option is set', async () => {
    jest.useFakeTimers();

    announce('Delayed message', { delay: 500 });

    const politeRegion = document.getElementById('a11y-announcer-polite');
    expect(politeRegion).toHaveTextContent('');

    jest.advanceTimersByTime(500);

    await waitFor(() => {
      expect(politeRegion).toHaveTextContent('Delayed message');
    });

    jest.useRealTimers();
  });

  it('should clear announcement after clearAfter duration', async () => {
    jest.useFakeTimers();

    announce('Temporary message', { clearAfter: 1000 });

    await act(async () => {
      await Promise.resolve();
    });

    const politeRegion = document.getElementById('a11y-announcer-polite');
    expect(politeRegion).toHaveTextContent('Temporary message');

    jest.advanceTimersByTime(1000);

    await waitFor(() => {
      expect(politeRegion).toHaveTextContent('');
    });

    jest.useRealTimers();
  });
});

describe('announceError', () => {
  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should announce with assertive politeness', async () => {
    announceError('Error occurred');

    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion).toHaveTextContent('Error occurred');
    });
  });
});

describe('announceSuccess', () => {
  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should announce with polite politeness', async () => {
    announceSuccess('Success!');

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('Success!');
    });
  });
});

describe('clearAnnouncements', () => {
  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should clear all announcements', async () => {
    announce('Polite message');
    announceError('Error message');

    await waitFor(() => {
      expect(document.getElementById('a11y-announcer-polite')).toHaveTextContent(
        'Polite message'
      );
    });

    clearAnnouncements();

    expect(document.getElementById('a11y-announcer-polite')).toHaveTextContent('');
    expect(document.getElementById('a11y-announcer-assertive')).toHaveTextContent('');
  });
});

describe('useAnnouncer', () => {
  it('should return announce functions', () => {
    const { result } = renderHook(() => useAnnouncer());

    expect(result.current.announce).toBeDefined();
    expect(result.current.announceError).toBeDefined();
    expect(result.current.announceSuccess).toBeDefined();
    expect(result.current.clear).toBeDefined();
  });

  it('should create live regions on mount', () => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();

    renderHook(() => useAnnouncer());

    expect(document.getElementById('a11y-announcer')).toBeInTheDocument();
  });
});

describe('useLoadingAnnouncement', () => {
  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should announce when loading starts', async () => {
    const { rerender } = renderHook(
      ({ isLoading }) => useLoadingAnnouncement(isLoading, { loading: 'Loading data' }),
      { initialProps: { isLoading: false } }
    );

    rerender({ isLoading: true });

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('Loading data');
    });
  });

  it('should announce when loading completes', async () => {
    jest.useFakeTimers();

    const { rerender } = renderHook(
      ({ isLoading }) =>
        useLoadingAnnouncement(isLoading, { loading: 'Loading', loaded: 'Done loading' }),
      { initialProps: { isLoading: true } }
    );

    rerender({ isLoading: false });

    // Advance past the 100ms delay
    jest.advanceTimersByTime(100);

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('Done loading');
    });

    jest.useRealTimers();
  });
});

describe('useListCountAnnouncement', () => {
  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should announce when items are added', async () => {
    const { rerender } = renderHook(
      ({ count }) => useListCountAnnouncement(count, 'item'),
      { initialProps: { count: 3 } }
    );

    rerender({ count: 5 });

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('2 items added. Total: 5 items');
    });
  });

  it('should announce when items are removed', async () => {
    const { rerender } = renderHook(
      ({ count }) => useListCountAnnouncement(count, 'item'),
      { initialProps: { count: 5 } }
    );

    rerender({ count: 3 });

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('2 items removed. Total: 3 items');
    });
  });

  it('should use singular form for single item', async () => {
    const { rerender } = renderHook(
      ({ count }) => useListCountAnnouncement(count, 'task'),
      { initialProps: { count: 2 } }
    );

    rerender({ count: 1 });

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('1 task removed. Total: 1 task');
    });
  });
});

describe('useFormErrorAnnouncement', () => {
  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should announce single error', async () => {
    const { rerender } = renderHook(
      ({ errors }) => useFormErrorAnnouncement(errors),
      { initialProps: { errors: {} as Record<string, string> } }
    );

    rerender({ errors: { email: 'Invalid email address' } });

    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion).toHaveTextContent('Form error: Invalid email address');
    });
  });

  it('should announce multiple errors with count', async () => {
    const { rerender } = renderHook(
      ({ errors }) => useFormErrorAnnouncement(errors),
      { initialProps: { errors: {} as Record<string, string> } }
    );

    rerender({
      errors: {
        email: 'Invalid email',
        password: 'Too short',
        name: 'Required',
      },
    });

    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion).toHaveTextContent('3 form errors. First error: Invalid email');
    });
  });

  it('should not announce when errors are reduced', async () => {
    const { rerender } = renderHook(
      ({ errors }) => useFormErrorAnnouncement(errors),
      {
        initialProps: {
          errors: { email: 'Invalid', password: 'Too short' } as Record<string, string>,
        },
      }
    );

    // First announcement
    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion?.textContent).toBeTruthy();
    });

    // Clear for next check
    clearAnnouncements();

    // Reduce errors
    rerender({ errors: { email: 'Invalid' } });

    // Should not re-announce
    const assertiveRegion = document.getElementById('a11y-announcer-assertive');
    expect(assertiveRegion).toHaveTextContent('');
  });
});

describe('useLiveRegion', () => {
  it('should return polite live region props', () => {
    const { result } = renderHook(() => useLiveRegion('polite'));

    expect(result.current).toEqual({
      role: 'status',
      'aria-live': 'polite',
      'aria-atomic': true,
    });
  });

  it('should return assertive live region props', () => {
    const { result } = renderHook(() => useLiveRegion('assertive'));

    expect(result.current).toEqual({
      role: 'alert',
      'aria-live': 'assertive',
      'aria-atomic': true,
    });
  });

  it('should default to polite', () => {
    const { result } = renderHook(() => useLiveRegion());

    expect(result.current['aria-live']).toBe('polite');
  });
});

describe('useDebouncedAnnounce', () => {
  beforeEach(() => {
    jest.useFakeTimers();
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should debounce announcements', async () => {
    const { result } = renderHook(() => useDebouncedAnnounce(300));

    // Multiple rapid announcements
    act(() => {
      result.current('First');
      result.current('Second');
      result.current('Third');
    });

    // Nothing announced yet
    const politeRegion = document.getElementById('a11y-announcer-polite');
    expect(politeRegion).toHaveTextContent('');

    // Advance past debounce
    act(() => {
      jest.advanceTimersByTime(300);
    });

    // Only last announcement should be made
    await waitFor(() => {
      expect(politeRegion).toHaveTextContent('Third');
    });
  });

  it('should clear timeout on unmount', () => {
    const clearTimeoutSpy = jest.spyOn(global, 'clearTimeout');

    const { unmount, result } = renderHook(() => useDebouncedAnnounce(300));

    act(() => {
      result.current('Test');
    });

    unmount();

    expect(clearTimeoutSpy).toHaveBeenCalled();

    clearTimeoutSpy.mockRestore();
  });
});

describe('AnnouncerProvider and useAnnouncerContext', () => {
  function TestComponent() {
    const { announce, announceError, announceSuccess, clear } = useAnnouncerContext();

    return (
      <div>
        <button onClick={() => announce('Polite')}>Announce</button>
        <button onClick={() => announceError('Error')}>Error</button>
        <button onClick={() => announceSuccess('Success')}>Success</button>
        <button onClick={clear}>Clear</button>
      </div>
    );
  }

  beforeEach(() => {
    const existing = document.getElementById('a11y-announcer');
    if (existing) existing.remove();
  });

  it('should provide announcer through context', async () => {
    render(
      <AnnouncerProvider>
        <TestComponent />
      </AnnouncerProvider>
    );

    fireEvent.click(screen.getByText('Announce'));

    await waitFor(() => {
      const politeRegion = document.getElementById('a11y-announcer-polite');
      expect(politeRegion).toHaveTextContent('Polite');
    });
  });

  it('should work without provider (fallback)', async () => {
    render(<TestComponent />);

    fireEvent.click(screen.getByText('Error'));

    await waitFor(() => {
      const assertiveRegion = document.getElementById('a11y-announcer-assertive');
      expect(assertiveRegion).toHaveTextContent('Error');
    });
  });
});

// Helper for tests
function fireEvent(element: Element, event: Event) {
  element.dispatchEvent(event);
}

// Use React Testing Library's fireEvent
import { fireEvent as rtlFireEvent } from '@testing-library/react';

Object.assign(fireEvent, rtlFireEvent);
