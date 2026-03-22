/**
 * @fileoverview Focus Management Utilities
 *
 * Provides utilities for managing focus in accessible applications,
 * including focus trapping, focus restoration, and skip links.
 *
 * @module lib/a11y/focus-management
 *
 * @example
 * // Focus trap in modal
 * const { activate, deactivate } = useFocusTrap(modalRef);
 *
 * @example
 * // Focus restoration
 * const restoreFocus = useFocusReturn();
 * // When modal closes: restoreFocus();
 */

import { useRef, useEffect, useCallback, useState } from 'react';

/**
 * Focusable element selectors
 */
const FOCUSABLE_SELECTORS = [
  'a[href]',
  'area[href]',
  'input:not([disabled]):not([type="hidden"])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  'button:not([disabled])',
  'iframe',
  'object',
  'embed',
  '[contenteditable]',
  '[tabindex]:not([tabindex="-1"])',
].join(', ');

/**
 * Get all focusable elements within a container
 */
export function getFocusableElements(container: HTMLElement): HTMLElement[] {
  const elements = container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTORS);
  return Array.from(elements).filter(
    (el) => !el.hasAttribute('disabled') && el.offsetParent !== null
  );
}

/**
 * Get the first focusable element in a container
 */
export function getFirstFocusable(container: HTMLElement): HTMLElement | null {
  const elements = getFocusableElements(container);
  return elements[0] ?? null;
}

/**
 * Get the last focusable element in a container
 */
export function getLastFocusable(container: HTMLElement): HTMLElement | null {
  const elements = getFocusableElements(container);
  return elements[elements.length - 1] ?? null;
}

/**
 * Options for focus trap
 */
export interface FocusTrapOptions {
  /** Initial element to focus (defaults to first focusable) */
  initialFocus?: HTMLElement | null;
  /** Whether to return focus to trigger on deactivation */
  returnFocusOnDeactivate?: boolean;
  /** Escape key closes trap */
  escapeDeactivates?: boolean;
  /** Callback when escape is pressed */
  onEscape?: () => void;
  /** Callback when focus leaves trap (click outside) */
  onClickOutside?: () => void;
  /** Allow clicks outside to close */
  clickOutsideDeactivates?: boolean;
}

/**
 * Focus trap result
 */
export interface FocusTrapResult {
  /** Activate the focus trap */
  activate: () => void;
  /** Deactivate the focus trap */
  deactivate: () => void;
  /** Whether trap is currently active */
  isActive: boolean;
}

/**
 * Hook to create a focus trap within a container
 *
 * @param containerRef - Ref to the container element
 * @param options - Focus trap options
 * @returns Focus trap controls
 *
 * @example
 * function Modal({ open, onClose, children }) {
 *   const modalRef = useRef<HTMLDivElement>(null);
 *   const { activate, deactivate } = useFocusTrap(modalRef, {
 *     escapeDeactivates: true,
 *     onEscape: onClose,
 *   });
 *
 *   useEffect(() => {
 *     if (open) activate();
 *     else deactivate();
 *   }, [open]);
 *
 *   return <div ref={modalRef}>{children}</div>;
 * }
 */
export function useFocusTrap(
  containerRef: React.RefObject<HTMLElement>,
  options: FocusTrapOptions = {}
): FocusTrapResult {
  const {
    initialFocus,
    returnFocusOnDeactivate = true,
    escapeDeactivates = true,
    onEscape,
    onClickOutside,
    clickOutsideDeactivates = false,
  } = options;

  const [isActive, setIsActive] = useState(false);
  const previouslyFocusedRef = useRef<HTMLElement | null>(null);

  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (!containerRef.current) return;

      // Handle Escape
      if (event.key === 'Escape' && escapeDeactivates) {
        event.preventDefault();
        onEscape?.();
        return;
      }

      // Handle Tab
      if (event.key === 'Tab') {
        const focusableElements = getFocusableElements(containerRef.current);
        if (focusableElements.length === 0) return;

        const firstElement = focusableElements[0];
        const lastElement = focusableElements[focusableElements.length - 1];

        if (event.shiftKey) {
          // Shift + Tab
          if (document.activeElement === firstElement) {
            event.preventDefault();
            lastElement.focus();
          }
        } else {
          // Tab
          if (document.activeElement === lastElement) {
            event.preventDefault();
            firstElement.focus();
          }
        }
      }
    },
    [containerRef, escapeDeactivates, onEscape]
  );

  const handleClickOutside = useCallback(
    (event: MouseEvent) => {
      if (!containerRef.current) return;

      const target = event.target as Node;
      if (!containerRef.current.contains(target)) {
        if (clickOutsideDeactivates) {
          onClickOutside?.();
        }
      }
    },
    [containerRef, clickOutsideDeactivates, onClickOutside]
  );

  const activate = useCallback(() => {
    if (!containerRef.current) return;

    // Store currently focused element
    previouslyFocusedRef.current = document.activeElement as HTMLElement;

    // Focus initial element or first focusable
    const elementToFocus = initialFocus ?? getFirstFocusable(containerRef.current);
    if (elementToFocus) {
      // Small delay to ensure DOM is ready
      requestAnimationFrame(() => {
        elementToFocus.focus();
      });
    }

    setIsActive(true);
  }, [containerRef, initialFocus]);

  const deactivate = useCallback(() => {
    // Return focus to previously focused element
    if (returnFocusOnDeactivate && previouslyFocusedRef.current) {
      requestAnimationFrame(() => {
        previouslyFocusedRef.current?.focus();
      });
    }

    setIsActive(false);
  }, [returnFocusOnDeactivate]);

  // Add event listeners when active
  useEffect(() => {
    if (isActive) {
      document.addEventListener('keydown', handleKeyDown);
      document.addEventListener('mousedown', handleClickOutside);

      return () => {
        document.removeEventListener('keydown', handleKeyDown);
        document.removeEventListener('mousedown', handleClickOutside);
      };
    }
  }, [isActive, handleKeyDown, handleClickOutside]);

  return { activate, deactivate, isActive };
}

/**
 * Hook to save and restore focus
 *
 * @returns Function to restore focus to the previously focused element
 *
 * @example
 * function Modal({ onClose }) {
 *   const restoreFocus = useFocusReturn();
 *
 *   const handleClose = () => {
 *     restoreFocus();
 *     onClose();
 *   };
 *
 *   return <button onClick={handleClose}>Close</button>;
 * }
 */
export function useFocusReturn(): () => void {
  const previouslyFocusedRef = useRef<HTMLElement | null>(null);

  // Store currently focused element on mount
  useEffect(() => {
    previouslyFocusedRef.current = document.activeElement as HTMLElement;
  }, []);

  return useCallback(() => {
    if (previouslyFocusedRef.current) {
      requestAnimationFrame(() => {
        previouslyFocusedRef.current?.focus();
      });
    }
  }, []);
}

/**
 * Hook to focus an element on mount
 *
 * @param elementRef - Ref to the element to focus
 * @param options - Focus options
 *
 * @example
 * function SearchInput() {
 *   const inputRef = useRef<HTMLInputElement>(null);
 *   useFocusOnMount(inputRef);
 *
 *   return <input ref={inputRef} />;
 * }
 */
export function useFocusOnMount(
  elementRef: React.RefObject<HTMLElement>,
  options: { preventScroll?: boolean; delay?: number } = {}
): void {
  const { preventScroll = false, delay = 0 } = options;

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      elementRef.current?.focus({ preventScroll });
    }, delay);

    return () => clearTimeout(timeoutId);
  }, [elementRef, preventScroll, delay]);
}

/**
 * Hook to manage focus within a roving tabindex container
 *
 * @param containerRef - Ref to the container element
 * @param options - Roving options
 * @returns Current focused index and control functions
 *
 * @example
 * function ToolbarButtons() {
 *   const containerRef = useRef<HTMLDivElement>(null);
 *   const { focusedIndex, setFocusedIndex } = useRovingTabIndex(containerRef);
 *
 *   return (
 *     <div ref={containerRef} role="toolbar">
 *       {items.map((item, i) => (
 *         <button
 *           key={i}
 *           tabIndex={i === focusedIndex ? 0 : -1}
 *         >
 *           {item}
 *         </button>
 *       ))}
 *     </div>
 *   );
 * }
 */
export function useRovingTabIndex(
  containerRef: React.RefObject<HTMLElement>,
  options: {
    /** Whether navigation wraps around */
    wrap?: boolean;
    /** Whether to use horizontal or vertical arrows */
    orientation?: 'horizontal' | 'vertical' | 'both';
    /** Initial focused index */
    initialIndex?: number;
  } = {}
): {
  focusedIndex: number;
  setFocusedIndex: (index: number) => void;
  focusFirst: () => void;
  focusLast: () => void;
  focusNext: () => void;
  focusPrevious: () => void;
} {
  const { wrap = true, orientation = 'horizontal', initialIndex = 0 } = options;
  const [focusedIndex, setFocusedIndex] = useState(initialIndex);

  const getFocusableCount = useCallback(() => {
    if (!containerRef.current) return 0;
    return getFocusableElements(containerRef.current).length;
  }, [containerRef]);

  const focusAt = useCallback(
    (index: number) => {
      if (!containerRef.current) return;
      const elements = getFocusableElements(containerRef.current);
      if (elements[index]) {
        elements[index].focus();
        setFocusedIndex(index);
      }
    },
    [containerRef]
  );

  const focusFirst = useCallback(() => focusAt(0), [focusAt]);

  const focusLast = useCallback(() => {
    focusAt(getFocusableCount() - 1);
  }, [focusAt, getFocusableCount]);

  const focusNext = useCallback(() => {
    const count = getFocusableCount();
    if (count === 0) return;

    let nextIndex = focusedIndex + 1;
    if (nextIndex >= count) {
      nextIndex = wrap ? 0 : count - 1;
    }
    focusAt(nextIndex);
  }, [focusedIndex, getFocusableCount, wrap, focusAt]);

  const focusPrevious = useCallback(() => {
    const count = getFocusableCount();
    if (count === 0) return;

    let prevIndex = focusedIndex - 1;
    if (prevIndex < 0) {
      prevIndex = wrap ? count - 1 : 0;
    }
    focusAt(prevIndex);
  }, [focusedIndex, getFocusableCount, wrap, focusAt]);

  useEffect(() => {
    if (!containerRef.current) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      const isHorizontal = orientation === 'horizontal' || orientation === 'both';
      const isVertical = orientation === 'vertical' || orientation === 'both';

      switch (event.key) {
        case 'ArrowRight':
          if (isHorizontal) {
            event.preventDefault();
            focusNext();
          }
          break;
        case 'ArrowLeft':
          if (isHorizontal) {
            event.preventDefault();
            focusPrevious();
          }
          break;
        case 'ArrowDown':
          if (isVertical) {
            event.preventDefault();
            focusNext();
          }
          break;
        case 'ArrowUp':
          if (isVertical) {
            event.preventDefault();
            focusPrevious();
          }
          break;
        case 'Home':
          event.preventDefault();
          focusFirst();
          break;
        case 'End':
          event.preventDefault();
          focusLast();
          break;
      }
    };

    const container = containerRef.current;
    container.addEventListener('keydown', handleKeyDown);

    return () => {
      container.removeEventListener('keydown', handleKeyDown);
    };
  }, [containerRef, orientation, focusNext, focusPrevious, focusFirst, focusLast]);

  return {
    focusedIndex,
    setFocusedIndex,
    focusFirst,
    focusLast,
    focusNext,
    focusPrevious,
  };
}

/**
 * Hook to detect if user is navigating with keyboard
 *
 * @returns Whether keyboard navigation is being used
 *
 * @example
 * function App() {
 *   const isKeyboardUser = useKeyboardNavigation();
 *
 *   return (
 *     <div className={isKeyboardUser ? 'keyboard-user' : ''}>
 *       {children}
 *     </div>
 *   );
 * }
 */
export function useKeyboardNavigation(): boolean {
  const [isKeyboardUser, setIsKeyboardUser] = useState(false);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Tab') {
        setIsKeyboardUser(true);
      }
    };

    const handleMouseDown = () => {
      setIsKeyboardUser(false);
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('mousedown', handleMouseDown);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('mousedown', handleMouseDown);
    };
  }, []);

  return isKeyboardUser;
}

/**
 * Focus the skip link target (main content)
 *
 * @param targetId - ID of the target element
 */
export function focusSkipTarget(targetId: string = 'main-content'): void {
  const target = document.getElementById(targetId);
  if (target) {
    // Make element temporarily focusable if needed
    if (!target.hasAttribute('tabindex')) {
      target.setAttribute('tabindex', '-1');
    }
    target.focus();
  }
}
