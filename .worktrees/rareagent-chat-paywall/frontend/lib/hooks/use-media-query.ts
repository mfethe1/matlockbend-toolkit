/**
 * @fileoverview Media Query Hook
 *
 * Provides hooks for responsive design and media query matching.
 * Essential for building adaptive user interfaces.
 *
 * @module lib/hooks/use-media-query
 */

import { useState, useEffect, useCallback, useMemo } from 'react';

/**
 * Hook that tracks if a CSS media query matches.
 * Updates automatically when the match state changes.
 *
 * @param query - CSS media query string
 * @returns Whether the media query currently matches
 *
 * @example
 * function ResponsiveComponent() {
 *   const isMobile = useMediaQuery('(max-width: 768px)');
 *   const prefersDark = useMediaQuery('(prefers-color-scheme: dark)');
 *   const prefersReducedMotion = useMediaQuery('(prefers-reduced-motion: reduce)');
 *
 *   return (
 *     <div className={isMobile ? 'mobile-layout' : 'desktop-layout'}>
 *       {prefersDark ? <DarkTheme /> : <LightTheme />}
 *     </div>
 *   );
 * }
 */
export function useMediaQuery(query: string): boolean {
  // Initialize with false for SSR, will update on client
  const [matches, setMatches] = useState(false);

  useEffect(() => {
    // Check if window is available (SSR safety)
    if (typeof window === 'undefined' || !window.matchMedia) {
      return;
    }

    const mediaQuery = window.matchMedia(query);

    // Set initial value
    setMatches(mediaQuery.matches);

    // Handler for changes
    const handler = (event: MediaQueryListEvent) => {
      setMatches(event.matches);
    };

    // Modern browsers use addEventListener
    if (mediaQuery.addEventListener) {
      mediaQuery.addEventListener('change', handler);
      return () => mediaQuery.removeEventListener('change', handler);
    } else {
      // Fallback for older browsers
      mediaQuery.addListener(handler);
      return () => mediaQuery.removeListener(handler);
    }
  }, [query]);

  return matches;
}

/**
 * Predefined breakpoint values matching Tailwind CSS defaults.
 */
export const BREAKPOINTS = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  '2xl': 1536,
} as const;

export type Breakpoint = keyof typeof BREAKPOINTS;

/**
 * Hook that returns the current responsive breakpoint.
 * Useful for conditional rendering based on screen size.
 *
 * @returns Object with current breakpoint and boolean flags for each breakpoint
 *
 * @example
 * function Layout() {
 *   const { current, isMobile, isTablet, isDesktop, breakpoint } = useBreakpoint();
 *
 *   return (
 *     <div>
 *       <p>Current breakpoint: {current}</p>
 *       {isMobile && <MobileNav />}
 *       {isDesktop && <DesktopSidebar />}
 *     </div>
 *   );
 * }
 */
export function useBreakpoint(): {
  current: Breakpoint | 'xs';
  breakpoint: number;
  isXs: boolean;
  isSm: boolean;
  isMd: boolean;
  isLg: boolean;
  isXl: boolean;
  is2xl: boolean;
  isMobile: boolean;
  isTablet: boolean;
  isDesktop: boolean;
  isAtLeast: (bp: Breakpoint) => boolean;
  isAtMost: (bp: Breakpoint) => boolean;
} {
  const isSm = useMediaQuery(`(min-width: ${BREAKPOINTS.sm}px)`);
  const isMd = useMediaQuery(`(min-width: ${BREAKPOINTS.md}px)`);
  const isLg = useMediaQuery(`(min-width: ${BREAKPOINTS.lg}px)`);
  const isXl = useMediaQuery(`(min-width: ${BREAKPOINTS.xl}px)`);
  const is2xl = useMediaQuery(`(min-width: ${BREAKPOINTS['2xl']}px)`);

  const current: Breakpoint | 'xs' = useMemo(() => {
    if (is2xl) return '2xl';
    if (isXl) return 'xl';
    if (isLg) return 'lg';
    if (isMd) return 'md';
    if (isSm) return 'sm';
    return 'xs';
  }, [isSm, isMd, isLg, isXl, is2xl]);

  const breakpoint = useMemo(() => {
    if (current === 'xs') return 0;
    return BREAKPOINTS[current];
  }, [current]);

  const isAtLeast = useCallback(
    (bp: Breakpoint): boolean => {
      const bpValue = BREAKPOINTS[bp];
      return breakpoint >= bpValue;
    },
    [breakpoint]
  );

  const isAtMost = useCallback(
    (bp: Breakpoint): boolean => {
      const bpValue = BREAKPOINTS[bp];
      return breakpoint <= bpValue;
    },
    [breakpoint]
  );

  return useMemo(
    () => ({
      current,
      breakpoint,
      isXs: !isSm,
      isSm,
      isMd,
      isLg,
      isXl,
      is2xl,
      isMobile: !isMd,
      isTablet: isMd && !isLg,
      isDesktop: isLg,
      isAtLeast,
      isAtMost,
    }),
    [current, breakpoint, isSm, isMd, isLg, isXl, is2xl, isAtLeast, isAtMost]
  );
}

/**
 * Hook that detects user's preferred color scheme.
 *
 * @returns 'dark' | 'light' based on system preference
 *
 * @example
 * function ThemeProvider({ children }) {
 *   const preferredScheme = usePreferredColorScheme();
 *   const [theme, setTheme] = useState(preferredScheme);
 *
 *   useEffect(() => {
 *     setTheme(preferredScheme);
 *   }, [preferredScheme]);
 *
 *   return <ThemeContext.Provider value={theme}>{children}</ThemeContext.Provider>;
 * }
 */
export function usePreferredColorScheme(): 'dark' | 'light' {
  const prefersDark = useMediaQuery('(prefers-color-scheme: dark)');
  return prefersDark ? 'dark' : 'light';
}

/**
 * Hook that detects if user prefers reduced motion.
 * Use this to disable animations for accessibility.
 *
 * @returns true if user prefers reduced motion
 *
 * @example
 * function AnimatedComponent() {
 *   const prefersReducedMotion = usePrefersReducedMotion();
 *
 *   return (
 *     <motion.div
 *       animate={{ x: 100 }}
 *       transition={{ duration: prefersReducedMotion ? 0 : 0.3 }}
 *     />
 *   );
 * }
 */
export function usePrefersReducedMotion(): boolean {
  return useMediaQuery('(prefers-reduced-motion: reduce)');
}

/**
 * Hook that detects if user prefers high contrast.
 *
 * @returns true if user prefers high contrast
 *
 * @example
 * function AccessibleButton({ children }) {
 *   const prefersHighContrast = usePrefersHighContrast();
 *
 *   return (
 *     <button className={prefersHighContrast ? 'high-contrast-btn' : 'normal-btn'}>
 *       {children}
 *     </button>
 *   );
 * }
 */
export function usePrefersHighContrast(): boolean {
  return useMediaQuery('(prefers-contrast: more)');
}

/**
 * Hook that detects device orientation.
 *
 * @returns 'portrait' | 'landscape'
 *
 * @example
 * function VideoPlayer() {
 *   const orientation = useOrientation();
 *
 *   return (
 *     <video
 *       className={orientation === 'landscape' ? 'fullscreen' : 'inline'}
 *     />
 *   );
 * }
 */
export function useOrientation(): 'portrait' | 'landscape' {
  const isLandscape = useMediaQuery('(orientation: landscape)');
  return isLandscape ? 'landscape' : 'portrait';
}

/**
 * Hook that tracks window dimensions.
 * Debounced to prevent excessive re-renders during resize.
 *
 * @param debounceMs - Debounce delay in milliseconds (default: 100)
 * @returns Object with width and height
 *
 * @example
 * function Canvas() {
 *   const { width, height } = useWindowSize();
 *
 *   return (
 *     <canvas
 *       width={width}
 *       height={height}
 *       style={{ width: '100%', height: '100%' }}
 *     />
 *   );
 * }
 */
export function useWindowSize(debounceMs = 100): {
  width: number;
  height: number;
} {
  const [size, setSize] = useState({
    width: typeof window !== 'undefined' ? window.innerWidth : 0,
    height: typeof window !== 'undefined' ? window.innerHeight : 0,
  });

  useEffect(() => {
    if (typeof window === 'undefined') return;

    let timeoutId: NodeJS.Timeout;

    const handleResize = () => {
      clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
        setSize({
          width: window.innerWidth,
          height: window.innerHeight,
        });
      }, debounceMs);
    };

    // Set initial size
    setSize({
      width: window.innerWidth,
      height: window.innerHeight,
    });

    window.addEventListener('resize', handleResize, { passive: true });
    return () => {
      clearTimeout(timeoutId);
      window.removeEventListener('resize', handleResize);
    };
  }, [debounceMs]);

  return size;
}
