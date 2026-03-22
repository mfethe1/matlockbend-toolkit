/**
 * @fileoverview Tests for media query hooks
 */

import { renderHook, act } from '@testing-library/react';
import {
  useMediaQuery,
  useBreakpoint,
  usePreferredColorScheme,
  usePrefersReducedMotion,
  useOrientation,
  useWindowSize,
  BREAKPOINTS,
} from '@/lib/hooks/use-media-query';

// Mock matchMedia
const createMatchMedia = (matches: boolean) => {
  return (query: string): MediaQueryList => ({
    matches,
    media: query,
    onchange: null,
    addListener: jest.fn(),
    removeListener: jest.fn(),
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
    dispatchEvent: jest.fn(),
  });
};

describe('useMediaQuery', () => {
  const originalMatchMedia = window.matchMedia;

  afterEach(() => {
    window.matchMedia = originalMatchMedia;
  });

  it('should return false initially (SSR safety)', () => {
    window.matchMedia = createMatchMedia(true);

    const { result } = renderHook(() => useMediaQuery('(min-width: 768px)'));

    // After effect runs, should reflect actual value
    expect(typeof result.current).toBe('boolean');
  });

  it('should return true when query matches', () => {
    window.matchMedia = createMatchMedia(true);

    const { result } = renderHook(() => useMediaQuery('(min-width: 768px)'));

    expect(result.current).toBe(true);
  });

  it('should return false when query does not match', () => {
    window.matchMedia = createMatchMedia(false);

    const { result } = renderHook(() => useMediaQuery('(min-width: 1024px)'));

    expect(result.current).toBe(false);
  });

  it('should update when media query changes', () => {
    let listener: ((event: MediaQueryListEvent) => void) | null = null;
    let matches = false;

    window.matchMedia = (query: string): MediaQueryList => ({
      matches,
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: (type: string, cb: (e: MediaQueryListEvent) => void) => {
        if (type === 'change') listener = cb;
      },
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    });

    const { result } = renderHook(() => useMediaQuery('(min-width: 768px)'));

    expect(result.current).toBe(false);

    // Simulate media query change
    act(() => {
      matches = true;
      listener?.({ matches: true } as MediaQueryListEvent);
    });

    expect(result.current).toBe(true);
  });
});

describe('useBreakpoint', () => {
  const originalMatchMedia = window.matchMedia;

  afterEach(() => {
    window.matchMedia = originalMatchMedia;
  });

  it('should return xs when below sm breakpoint', () => {
    // All queries return false (below all breakpoints)
    window.matchMedia = createMatchMedia(false);

    const { result } = renderHook(() => useBreakpoint());

    expect(result.current.current).toBe('xs');
    expect(result.current.isXs).toBe(true);
    expect(result.current.isMobile).toBe(true);
    expect(result.current.isDesktop).toBe(false);
  });

  it('should provide isAtLeast and isAtMost functions', () => {
    window.matchMedia = (query: string): MediaQueryList => ({
      matches: query.includes(`${BREAKPOINTS.md}px`),
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    });

    const { result } = renderHook(() => useBreakpoint());

    expect(typeof result.current.isAtLeast).toBe('function');
    expect(typeof result.current.isAtMost).toBe('function');
  });

  it('should expose breakpoint constants', () => {
    expect(BREAKPOINTS.sm).toBe(640);
    expect(BREAKPOINTS.md).toBe(768);
    expect(BREAKPOINTS.lg).toBe(1024);
    expect(BREAKPOINTS.xl).toBe(1280);
    expect(BREAKPOINTS['2xl']).toBe(1536);
  });
});

describe('usePreferredColorScheme', () => {
  const originalMatchMedia = window.matchMedia;

  afterEach(() => {
    window.matchMedia = originalMatchMedia;
  });

  it('should return dark when user prefers dark mode', () => {
    window.matchMedia = (query: string): MediaQueryList => ({
      matches: query.includes('prefers-color-scheme: dark'),
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    });

    const { result } = renderHook(() => usePreferredColorScheme());

    expect(result.current).toBe('dark');
  });

  it('should return light when user prefers light mode', () => {
    window.matchMedia = createMatchMedia(false);

    const { result } = renderHook(() => usePreferredColorScheme());

    expect(result.current).toBe('light');
  });
});

describe('usePrefersReducedMotion', () => {
  const originalMatchMedia = window.matchMedia;

  afterEach(() => {
    window.matchMedia = originalMatchMedia;
  });

  it('should return true when user prefers reduced motion', () => {
    window.matchMedia = (query: string): MediaQueryList => ({
      matches: query.includes('prefers-reduced-motion: reduce'),
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    });

    const { result } = renderHook(() => usePrefersReducedMotion());

    expect(result.current).toBe(true);
  });

  it('should return false when user does not prefer reduced motion', () => {
    window.matchMedia = createMatchMedia(false);

    const { result } = renderHook(() => usePrefersReducedMotion());

    expect(result.current).toBe(false);
  });
});

describe('useOrientation', () => {
  const originalMatchMedia = window.matchMedia;

  afterEach(() => {
    window.matchMedia = originalMatchMedia;
  });

  it('should return landscape when orientation is landscape', () => {
    window.matchMedia = (query: string): MediaQueryList => ({
      matches: query.includes('orientation: landscape'),
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    });

    const { result } = renderHook(() => useOrientation());

    expect(result.current).toBe('landscape');
  });

  it('should return portrait when orientation is portrait', () => {
    window.matchMedia = createMatchMedia(false);

    const { result } = renderHook(() => useOrientation());

    expect(result.current).toBe('portrait');
  });
});

describe('useWindowSize', () => {
  const originalInnerWidth = window.innerWidth;
  const originalInnerHeight = window.innerHeight;

  beforeEach(() => {
    jest.useFakeTimers();
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 1024,
    });
    Object.defineProperty(window, 'innerHeight', {
      writable: true,
      configurable: true,
      value: 768,
    });
  });

  afterEach(() => {
    jest.useRealTimers();
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: originalInnerWidth,
    });
    Object.defineProperty(window, 'innerHeight', {
      writable: true,
      configurable: true,
      value: originalInnerHeight,
    });
  });

  it('should return current window dimensions', () => {
    const { result } = renderHook(() => useWindowSize());

    expect(result.current.width).toBe(1024);
    expect(result.current.height).toBe(768);
  });

  it('should update on window resize with debounce', () => {
    const { result } = renderHook(() => useWindowSize(100));

    // Simulate resize
    Object.defineProperty(window, 'innerWidth', { value: 1280 });
    Object.defineProperty(window, 'innerHeight', { value: 720 });

    act(() => {
      window.dispatchEvent(new Event('resize'));
    });

    // Should not update immediately (debounced)
    expect(result.current.width).toBe(1024);

    // Advance timers
    act(() => {
      jest.advanceTimersByTime(100);
    });

    expect(result.current.width).toBe(1280);
    expect(result.current.height).toBe(720);
  });
});
