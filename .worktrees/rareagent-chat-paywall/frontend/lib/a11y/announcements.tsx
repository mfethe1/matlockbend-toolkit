/**
 * @fileoverview Screen Reader Announcement Utilities
 *
 * Provides utilities for announcing content to screen readers
 * via ARIA live regions.
 *
 * @module lib/a11y/announcements
 *
 * @example
 * // Announce a message
 * announce('File uploaded successfully');
 *
 * @example
 * // Use hook in component
 * const { announce } = useAnnouncer();
 * announce('3 items selected', 'polite');
 */

import { useCallback, useEffect, useRef, useState, createContext, useContext } from 'react';
import type { ReactNode, JSX } from 'react';

/**
 * Live region politeness levels
 */
export type Politeness = 'polite' | 'assertive' | 'off';

/**
 * Announcement options
 */
export interface AnnounceOptions {
  /** Politeness level (default: 'polite') */
  politeness?: Politeness;
  /** Delay before announcing (ms) */
  delay?: number;
  /** Clear announcement after duration (ms) */
  clearAfter?: number;
}

/**
 * Live region element ID
 */
const LIVE_REGION_ID = 'a11y-announcer';

/**
 * Create live region elements in the DOM
 */
function createLiveRegions(): void {
  // Check if already exists
  if (document.getElementById(LIVE_REGION_ID)) return;

  // Create container
  const container = document.createElement('div');
  container.id = LIVE_REGION_ID;
  container.style.cssText = `
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  `;

  // Create polite region
  const politeRegion = document.createElement('div');
  politeRegion.id = `${LIVE_REGION_ID}-polite`;
  politeRegion.setAttribute('role', 'status');
  politeRegion.setAttribute('aria-live', 'polite');
  politeRegion.setAttribute('aria-atomic', 'true');

  // Create assertive region
  const assertiveRegion = document.createElement('div');
  assertiveRegion.id = `${LIVE_REGION_ID}-assertive`;
  assertiveRegion.setAttribute('role', 'alert');
  assertiveRegion.setAttribute('aria-live', 'assertive');
  assertiveRegion.setAttribute('aria-atomic', 'true');

  container.appendChild(politeRegion);
  container.appendChild(assertiveRegion);
  document.body.appendChild(container);
}

/**
 * Get or create the live region for a politeness level
 */
function getLiveRegion(politeness: Politeness): HTMLElement | null {
  if (typeof document === 'undefined') return null;

  createLiveRegions();

  const id = `${LIVE_REGION_ID}-${politeness === 'assertive' ? 'assertive' : 'polite'}`;
  return document.getElementById(id);
}

/**
 * Announce a message to screen readers
 *
 * @param message - The message to announce
 * @param options - Announcement options
 *
 * @example
 * // Simple announcement
 * announce('Settings saved');
 *
 * @example
 * // Assertive announcement for errors
 * announce('Error: Invalid email address', { politeness: 'assertive' });
 *
 * @example
 * // Delayed announcement
 * announce('Loading complete', { delay: 500 });
 */
export function announce(
  message: string,
  options: AnnounceOptions | Politeness = {}
): void {
  // Handle shorthand politeness argument
  const opts: AnnounceOptions =
    typeof options === 'string' ? { politeness: options } : options;

  const { politeness = 'polite', delay = 0, clearAfter = 5000 } = opts;

  const doAnnounce = () => {
    const region = getLiveRegion(politeness);
    if (!region) return;

    // Clear and set message (forces announcement)
    region.textContent = '';
    requestAnimationFrame(() => {
      region.textContent = message;

      // Clear after duration
      if (clearAfter > 0) {
        setTimeout(() => {
          region.textContent = '';
        }, clearAfter);
      }
    });
  };

  if (delay > 0) {
    setTimeout(doAnnounce, delay);
  } else {
    doAnnounce();
  }
}

/**
 * Announce an error to screen readers (assertive)
 */
export function announceError(message: string): void {
  announce(message, { politeness: 'assertive' });
}

/**
 * Announce a success message to screen readers
 */
export function announceSuccess(message: string): void {
  announce(message, { politeness: 'polite' });
}

/**
 * Clear all announcements
 */
export function clearAnnouncements(): void {
  const polite = document.getElementById(`${LIVE_REGION_ID}-polite`);
  const assertive = document.getElementById(`${LIVE_REGION_ID}-assertive`);

  if (polite) polite.textContent = '';
  if (assertive) assertive.textContent = '';
}

/**
 * Hook to announce messages to screen readers
 *
 * @returns Announce function and clear function
 *
 * @example
 * function FormComponent() {
 *   const { announce, announceError, announceSuccess } = useAnnouncer();
 *
 *   const handleSubmit = async () => {
 *     try {
 *       await saveData();
 *       announceSuccess('Data saved successfully');
 *     } catch (e) {
 *       announceError('Failed to save data');
 *     }
 *   };
 *
 *   return <form onSubmit={handleSubmit}>...</form>;
 * }
 */
export function useAnnouncer(): {
  announce: (message: string, options?: AnnounceOptions | Politeness) => void;
  announceError: (message: string) => void;
  announceSuccess: (message: string) => void;
  clear: () => void;
} {
  // Ensure live regions exist on mount
  useEffect(() => {
    if (typeof document !== 'undefined') {
      createLiveRegions();
    }
  }, []);

  return {
    announce,
    announceError,
    announceSuccess,
    clear: clearAnnouncements,
  };
}

/**
 * Hook to announce loading states
 *
 * @param isLoading - Whether loading is in progress
 * @param messages - Loading and loaded messages
 *
 * @example
 * function DataList({ isLoading, data }) {
 *   useLoadingAnnouncement(isLoading, {
 *     loading: 'Loading data',
 *     loaded: `${data.length} items loaded`,
 *   });
 *
 *   return <List data={data} />;
 * }
 */
export function useLoadingAnnouncement(
  isLoading: boolean,
  messages: {
    loading?: string;
    loaded?: string;
  } = {}
): void {
  const { loading = 'Loading', loaded = 'Content loaded' } = messages;
  const wasLoadingRef = useRef(false);

  useEffect(() => {
    if (isLoading && !wasLoadingRef.current) {
      // Started loading
      announce(loading, { politeness: 'polite' });
    } else if (!isLoading && wasLoadingRef.current) {
      // Finished loading
      announce(loaded, { politeness: 'polite', delay: 100 });
    }

    wasLoadingRef.current = isLoading;
  }, [isLoading, loading, loaded]);
}

/**
 * Hook to announce list changes
 *
 * @param count - Current item count
 * @param label - Item label (singular)
 *
 * @example
 * function TodoList({ items }) {
 *   useListCountAnnouncement(items.length, 'todo');
 *
 *   return <ul>{items.map(...)}</ul>;
 * }
 */
export function useListCountAnnouncement(count: number, label: string): void {
  const previousCountRef = useRef(count);

  useEffect(() => {
    const previousCount = previousCountRef.current;

    if (count !== previousCount) {
      const plural = count === 1 ? label : `${label}s`;
      const diff = count - previousCount;

      if (diff > 0) {
        announce(`${diff} ${diff === 1 ? label : `${label}s`} added. Total: ${count} ${plural}`);
      } else {
        announce(
          `${Math.abs(diff)} ${Math.abs(diff) === 1 ? label : `${label}s`} removed. Total: ${count} ${plural}`
        );
      }
    }

    previousCountRef.current = count;
  }, [count, label]);
}

/**
 * Hook to announce form validation errors
 *
 * @param errors - Record of field errors
 *
 * @example
 * function Form() {
 *   const { errors } = useForm();
 *   useFormErrorAnnouncement(errors);
 *
 *   return <form>...</form>;
 * }
 */
export function useFormErrorAnnouncement(
  errors: Record<string, string | undefined>
): void {
  const previousErrorCountRef = useRef(0);

  useEffect(() => {
    const errorMessages = Object.values(errors).filter(Boolean) as string[];
    const errorCount = errorMessages.length;

    // Only announce when errors increase (form submission)
    if (errorCount > 0 && errorCount > previousErrorCountRef.current) {
      if (errorCount === 1) {
        announceError(`Form error: ${errorMessages[0]}`);
      } else {
        announceError(`${errorCount} form errors. First error: ${errorMessages[0]}`);
      }
    }

    previousErrorCountRef.current = errorCount;
  }, [errors]);
}

/**
 * Context for announcer (optional, for component tree)
 */
interface AnnouncerContextValue {
  announce: (message: string, options?: AnnounceOptions | Politeness) => void;
  announceError: (message: string) => void;
  announceSuccess: (message: string) => void;
  clear: () => void;
}

const AnnouncerContext = createContext<AnnouncerContextValue | null>(null);

/**
 * Provider for announcer context
 *
 * @example
 * // In app root
 * <AnnouncerProvider>
 *   <App />
 * </AnnouncerProvider>
 *
 * // In any component
 * const { announce } = useAnnouncerContext();
 */
export function AnnouncerProvider({ children }: { children: ReactNode }): JSX.Element {
  const announcer = useAnnouncer();

  return (
    <AnnouncerContext.Provider value={announcer}>
      {children}
    </AnnouncerContext.Provider>
  );
}

/**
 * Hook to use announcer from context
 */
export function useAnnouncerContext(): AnnouncerContextValue {
  const context = useContext(AnnouncerContext);

  if (!context) {
    // Return default announcer if no provider
    return {
      announce,
      announceError,
      announceSuccess,
      clear: clearAnnouncements,
    };
  }

  return context;
}

/**
 * Hook to create an inline live region
 *
 * @param politeness - Politeness level
 * @returns Props to spread on the live region element
 *
 * @example
 * function StatusMessage({ message }) {
 *   const liveRegionProps = useLiveRegion('polite');
 *
 *   return <div {...liveRegionProps}>{message}</div>;
 * }
 */
export function useLiveRegion(politeness: Politeness = 'polite'): {
  role: string;
  'aria-live': Politeness;
  'aria-atomic': boolean;
} {
  return {
    role: politeness === 'assertive' ? 'alert' : 'status',
    'aria-live': politeness,
    'aria-atomic': true,
  };
}

/**
 * Hook to debounce announcements
 *
 * Useful when you want to wait for rapid changes to settle
 * before announcing (e.g., filtering a list)
 *
 * @param delay - Debounce delay in ms
 * @returns Debounced announce function
 *
 * @example
 * function FilteredList({ items, filter }) {
 *   const debouncedAnnounce = useDebouncedAnnounce(500);
 *
 *   useEffect(() => {
 *     debouncedAnnounce(`Showing ${items.length} results for "${filter}"`);
 *   }, [items.length, filter]);
 *
 *   return <List items={items} />;
 * }
 */
export function useDebouncedAnnounce(
  delay: number = 300
): (message: string, options?: AnnounceOptions | Politeness) => void {
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return useCallback(
    (message: string, options?: AnnounceOptions | Politeness) => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }

      timeoutRef.current = setTimeout(() => {
        announce(message, options);
      }, delay);
    },
    [delay]
  );
}
