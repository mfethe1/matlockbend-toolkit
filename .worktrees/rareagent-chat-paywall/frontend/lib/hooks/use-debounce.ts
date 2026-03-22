/**
 * @fileoverview Debounce and Throttle Hooks
 *
 * Provides hooks for rate-limiting function calls and values.
 * Essential for search inputs, resize handlers, and scroll events.
 *
 * @module lib/hooks/use-debounce
 */

import { useState, useEffect, useRef, useCallback, useMemo } from 'react';

/**
 * Returns a debounced version of the input value.
 * The returned value only updates after the specified delay
 * has passed without the input value changing.
 *
 * @param value - The value to debounce
 * @param delay - Delay in milliseconds (default: 300ms)
 * @returns The debounced value
 *
 * @example
 * function SearchInput() {
 *   const [search, setSearch] = useState('');
 *   const debouncedSearch = useDebounce(search, 300);
 *
 *   useEffect(() => {
 *     if (debouncedSearch) {
 *       searchApi(debouncedSearch);
 *     }
 *   }, [debouncedSearch]);
 *
 *   return <input value={search} onChange={(e) => setSearch(e.target.value)} />;
 * }
 */
export function useDebounce<T>(value: T, delay = 300): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(timer);
    };
  }, [value, delay]);

  return debouncedValue;
}

/**
 * Returns a debounced callback function.
 * The callback will only execute after the specified delay
 * has passed since the last invocation.
 *
 * @param callback - The function to debounce
 * @param delay - Delay in milliseconds (default: 300ms)
 * @returns Object containing the debounced function, cancel, and flush methods
 *
 * @example
 * function AutoSave() {
 *   const { debounced: saveDebounced, isPending } = useDebouncedCallback(
 *     async (data) => {
 *       await saveToServer(data);
 *     },
 *     1000
 *   );
 *
 *   return (
 *     <div>
 *       <textarea onChange={(e) => saveDebounced(e.target.value)} />
 *       {isPending && <span>Saving...</span>}
 *     </div>
 *   );
 * }
 */
export function useDebouncedCallback<T extends (...args: unknown[]) => unknown>(
  callback: T,
  delay = 300
): {
  debounced: (...args: Parameters<T>) => void;
  cancel: () => void;
  flush: () => void;
  isPending: boolean;
} {
  const callbackRef = useRef(callback);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const pendingArgsRef = useRef<Parameters<T> | null>(null);
  const [isPending, setIsPending] = useState(false);

  // Update callback ref on each render
  useEffect(() => {
    callbackRef.current = callback;
  }, [callback]);

  const cancel = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
      pendingArgsRef.current = null;
      setIsPending(false);
    }
  }, []);

  const flush = useCallback(() => {
    if (timeoutRef.current && pendingArgsRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
      const args = pendingArgsRef.current;
      pendingArgsRef.current = null;
      setIsPending(false);
      callbackRef.current(...args);
    }
  }, []);

  const debounced = useCallback(
    (...args: Parameters<T>) => {
      pendingArgsRef.current = args;
      setIsPending(true);

      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }

      timeoutRef.current = setTimeout(() => {
        timeoutRef.current = null;
        pendingArgsRef.current = null;
        setIsPending(false);
        callbackRef.current(...args);
      }, delay);
    },
    [delay]
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return useMemo(
    () => ({ debounced, cancel, flush, isPending }),
    [debounced, cancel, flush, isPending]
  );
}

/**
 * Returns a throttled callback function.
 * The callback will execute at most once per specified interval.
 * Uses leading edge execution (fires immediately on first call).
 *
 * @param callback - The function to throttle
 * @param interval - Minimum interval between calls in milliseconds (default: 300ms)
 * @returns Object containing the throttled function and cancel method
 *
 * @example
 * function ScrollTracker() {
 *   const { throttled: handleScroll } = useThrottledCallback(
 *     (scrollY) => {
 *       analytics.track('scroll', { position: scrollY });
 *     },
 *     100
 *   );
 *
 *   useEffect(() => {
 *     const onScroll = () => handleScroll(window.scrollY);
 *     window.addEventListener('scroll', onScroll, { passive: true });
 *     return () => window.removeEventListener('scroll', onScroll);
 *   }, [handleScroll]);
 *
 *   return <div>...</div>;
 * }
 */
export function useThrottledCallback<T extends (...args: unknown[]) => unknown>(
  callback: T,
  interval = 300,
  options: { leading?: boolean; trailing?: boolean } = {}
): {
  throttled: (...args: Parameters<T>) => void;
  cancel: () => void;
} {
  const { leading = true, trailing = true } = options;
  const callbackRef = useRef(callback);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const lastCallTimeRef = useRef<number | null>(null);
  const pendingArgsRef = useRef<Parameters<T> | null>(null);

  // Update callback ref on each render
  useEffect(() => {
    callbackRef.current = callback;
  }, [callback]);

  const cancel = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
    lastCallTimeRef.current = null;
    pendingArgsRef.current = null;
  }, []);

  const throttled = useCallback(
    (...args: Parameters<T>) => {
      const now = Date.now();
      const lastCallTime = lastCallTimeRef.current;
      const timeSinceLastCall = lastCallTime ? now - lastCallTime : interval;

      if (timeSinceLastCall >= interval) {
        // Enough time has passed, execute immediately
        if (leading) {
          lastCallTimeRef.current = now;
          callbackRef.current(...args);
        } else {
          pendingArgsRef.current = args;
          if (!timeoutRef.current) {
            timeoutRef.current = setTimeout(() => {
              timeoutRef.current = null;
              lastCallTimeRef.current = Date.now();
              if (pendingArgsRef.current) {
                callbackRef.current(...pendingArgsRef.current);
                pendingArgsRef.current = null;
              }
            }, interval);
          }
        }
      } else if (trailing) {
        // Store args for trailing call
        pendingArgsRef.current = args;
        if (!timeoutRef.current) {
          const remaining = interval - timeSinceLastCall;
          timeoutRef.current = setTimeout(() => {
            timeoutRef.current = null;
            lastCallTimeRef.current = Date.now();
            if (pendingArgsRef.current) {
              callbackRef.current(...pendingArgsRef.current);
              pendingArgsRef.current = null;
            }
          }, remaining);
        }
      }
    },
    [interval, leading, trailing]
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return useMemo(() => ({ throttled, cancel }), [throttled, cancel]);
}

/**
 * Returns a throttled version of the input value.
 * The returned value updates at most once per specified interval.
 *
 * @param value - The value to throttle
 * @param interval - Minimum interval between updates in milliseconds (default: 300ms)
 * @returns The throttled value
 *
 * @example
 * function ResizeDisplay() {
 *   const [windowSize, setWindowSize] = useState({ width: 0, height: 0 });
 *   const throttledSize = useThrottle(windowSize, 100);
 *
 *   useEffect(() => {
 *     const handleResize = () => {
 *       setWindowSize({ width: window.innerWidth, height: window.innerHeight });
 *     };
 *     window.addEventListener('resize', handleResize);
 *     return () => window.removeEventListener('resize', handleResize);
 *   }, []);
 *
 *   return <div>Size: {throttledSize.width}x{throttledSize.height}</div>;
 * }
 */
export function useThrottle<T>(value: T, interval = 300): T {
  const [throttledValue, setThrottledValue] = useState<T>(value);
  const lastUpdateRef = useRef<number>(Date.now());
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    const now = Date.now();
    const timeSinceLastUpdate = now - lastUpdateRef.current;

    if (timeSinceLastUpdate >= interval) {
      lastUpdateRef.current = now;
      setThrottledValue(value);
    } else {
      // Schedule update for remaining time
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
      timeoutRef.current = setTimeout(() => {
        lastUpdateRef.current = Date.now();
        setThrottledValue(value);
      }, interval - timeSinceLastUpdate);
    }

    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, [value, interval]);

  return throttledValue;
}
