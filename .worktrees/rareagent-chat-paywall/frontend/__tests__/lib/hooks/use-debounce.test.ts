/**
 * @fileoverview Tests for debounce and throttle hooks
 */

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  useDebounce,
  useDebouncedCallback,
  useThrottle,
  useThrottledCallback,
} from '@/lib/hooks/use-debounce';

describe('useDebounce', () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should return initial value immediately', () => {
    const { result } = renderHook(() => useDebounce('initial', 300));
    expect(result.current).toBe('initial');
  });

  it('should debounce value changes', async () => {
    const { result, rerender } = renderHook(
      ({ value }) => useDebounce(value, 300),
      { initialProps: { value: 'initial' } }
    );

    expect(result.current).toBe('initial');

    // Change value
    rerender({ value: 'changed' });

    // Value should not change immediately
    expect(result.current).toBe('initial');

    // Advance time past debounce delay
    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(result.current).toBe('changed');
  });

  it('should reset timer on subsequent changes', () => {
    const { result, rerender } = renderHook(
      ({ value }) => useDebounce(value, 300),
      { initialProps: { value: 'initial' } }
    );

    // Change value multiple times
    rerender({ value: 'first' });
    act(() => {
      jest.advanceTimersByTime(100);
    });

    rerender({ value: 'second' });
    act(() => {
      jest.advanceTimersByTime(100);
    });

    rerender({ value: 'third' });

    // Still should be initial since we keep resetting
    expect(result.current).toBe('initial');

    // Now wait full delay
    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(result.current).toBe('third');
  });

  it('should use custom delay', () => {
    const { result, rerender } = renderHook(
      ({ value }) => useDebounce(value, 500),
      { initialProps: { value: 'initial' } }
    );

    rerender({ value: 'changed' });

    act(() => {
      jest.advanceTimersByTime(300);
    });

    // Should still be initial (500ms delay)
    expect(result.current).toBe('initial');

    act(() => {
      jest.advanceTimersByTime(200);
    });

    expect(result.current).toBe('changed');
  });
});

describe('useDebouncedCallback', () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should debounce callback execution', () => {
    const callback = jest.fn();
    const { result } = renderHook(() => useDebouncedCallback(callback, 300));

    // Call debounced function
    act(() => {
      result.current.debounced('arg1');
    });

    expect(callback).not.toHaveBeenCalled();
    expect(result.current.isPending).toBe(true);

    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(callback).toHaveBeenCalledWith('arg1');
    expect(result.current.isPending).toBe(false);
  });

  it('should only call callback once for rapid calls', () => {
    const callback = jest.fn();
    const { result } = renderHook(() => useDebouncedCallback(callback, 300));

    act(() => {
      result.current.debounced('first');
      result.current.debounced('second');
      result.current.debounced('third');
    });

    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(callback).toHaveBeenCalledTimes(1);
    expect(callback).toHaveBeenCalledWith('third');
  });

  it('should cancel pending callback', () => {
    const callback = jest.fn();
    const { result } = renderHook(() => useDebouncedCallback(callback, 300));

    act(() => {
      result.current.debounced('arg');
    });

    expect(result.current.isPending).toBe(true);

    act(() => {
      result.current.cancel();
    });

    expect(result.current.isPending).toBe(false);

    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(callback).not.toHaveBeenCalled();
  });

  it('should flush pending callback immediately', () => {
    const callback = jest.fn();
    const { result } = renderHook(() => useDebouncedCallback(callback, 300));

    act(() => {
      result.current.debounced('arg');
    });

    act(() => {
      result.current.flush();
    });

    expect(callback).toHaveBeenCalledWith('arg');
    expect(result.current.isPending).toBe(false);
  });
});

describe('useThrottle', () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should return initial value immediately', () => {
    const { result } = renderHook(() => useThrottle('initial', 300));
    expect(result.current).toBe('initial');
  });

  it('should throttle value updates', () => {
    const { result, rerender } = renderHook(
      ({ value }) => useThrottle(value, 300),
      { initialProps: { value: 'initial' } }
    );

    // Change value immediately
    rerender({ value: 'first' });

    // Should update immediately (enough time has passed since mount)
    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(result.current).toBe('first');

    // Rapid changes
    rerender({ value: 'second' });
    rerender({ value: 'third' });

    // Should not update immediately
    act(() => {
      jest.advanceTimersByTime(100);
    });

    // Wait for throttle interval
    act(() => {
      jest.advanceTimersByTime(200);
    });

    expect(result.current).toBe('third');
  });
});

describe('useThrottledCallback', () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should execute immediately on first call (leading edge)', () => {
    const callback = jest.fn();
    const { result } = renderHook(() =>
      useThrottledCallback(callback, 300, { leading: true, trailing: true })
    );

    act(() => {
      result.current.throttled('arg1');
    });

    expect(callback).toHaveBeenCalledWith('arg1');
    expect(callback).toHaveBeenCalledTimes(1);
  });

  it('should throttle subsequent calls', () => {
    const callback = jest.fn();
    const { result } = renderHook(() =>
      useThrottledCallback(callback, 300, { leading: true, trailing: true })
    );

    act(() => {
      result.current.throttled('first');
      result.current.throttled('second');
      result.current.throttled('third');
    });

    // First call executes immediately
    expect(callback).toHaveBeenCalledTimes(1);
    expect(callback).toHaveBeenCalledWith('first');

    // Advance time for trailing call
    act(() => {
      jest.advanceTimersByTime(300);
    });

    // Trailing call with last args
    expect(callback).toHaveBeenCalledTimes(2);
    expect(callback).toHaveBeenLastCalledWith('third');
  });

  it('should cancel throttled callback', () => {
    const callback = jest.fn();
    const { result } = renderHook(() =>
      useThrottledCallback(callback, 300, { leading: false, trailing: true })
    );

    act(() => {
      result.current.throttled('arg');
    });

    act(() => {
      result.current.cancel();
    });

    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(callback).not.toHaveBeenCalled();
  });

  it('should respect leading: false option', () => {
    const callback = jest.fn();
    const { result } = renderHook(() =>
      useThrottledCallback(callback, 300, { leading: false, trailing: true })
    );

    act(() => {
      result.current.throttled('first');
    });

    // Should not execute immediately
    expect(callback).not.toHaveBeenCalled();

    act(() => {
      jest.advanceTimersByTime(300);
    });

    expect(callback).toHaveBeenCalledWith('first');
  });

  it('should respect trailing: false option', () => {
    const callback = jest.fn();
    const { result } = renderHook(() =>
      useThrottledCallback(callback, 300, { leading: true, trailing: false })
    );

    act(() => {
      result.current.throttled('first');
      result.current.throttled('second');
    });

    // First call executes immediately
    expect(callback).toHaveBeenCalledTimes(1);
    expect(callback).toHaveBeenCalledWith('first');

    act(() => {
      jest.advanceTimersByTime(300);
    });

    // No trailing call
    expect(callback).toHaveBeenCalledTimes(1);
  });
});
