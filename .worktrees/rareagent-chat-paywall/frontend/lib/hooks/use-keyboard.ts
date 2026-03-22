/**
 * @fileoverview Keyboard Shortcuts Hook
 *
 * Provides hooks for handling keyboard shortcuts and key events.
 * Essential for power users and accessibility.
 *
 * @module lib/hooks/use-keyboard
 */

import { useEffect, useCallback, useRef, useMemo } from 'react';

/**
 * Modifier keys that can be combined with regular keys.
 */
export type ModifierKey = 'ctrl' | 'alt' | 'shift' | 'meta' | 'mod';

/**
 * Configuration for a keyboard shortcut.
 */
export interface KeyboardShortcut {
  /** The key to listen for (e.g., 'k', 'Enter', 'Escape') */
  key: string;
  /** Modifier keys that must be pressed (mod = ctrl on Windows, cmd on Mac) */
  modifiers?: ModifierKey[];
  /** Callback when shortcut is triggered */
  handler: (event: KeyboardEvent) => void;
  /** Whether to prevent default browser behavior */
  preventDefault?: boolean;
  /** Whether to stop event propagation */
  stopPropagation?: boolean;
  /** Only trigger when target matches selector (or when not in an input) */
  enabledIn?: 'all' | 'inputs' | 'non-inputs';
  /** Description for help text or tooltips */
  description?: string;
}

/**
 * Options for useKeyboardShortcuts hook.
 */
export interface UseKeyboardShortcutsOptions {
  /** Whether shortcuts are enabled (default: true) */
  enabled?: boolean;
  /** Event type to listen for (default: 'keydown') */
  eventType?: 'keydown' | 'keyup' | 'keypress';
  /** Target element (default: document) */
  target?: HTMLElement | Document | null;
}

/**
 * Check if the event target is an input element.
 */
function isInputElement(target: EventTarget | null): boolean {
  if (!target || !(target instanceof HTMLElement)) return false;

  const tagName = target.tagName.toLowerCase();
  const isInput = tagName === 'input' || tagName === 'textarea' || tagName === 'select';
  const isContentEditable = target.isContentEditable;

  return isInput || isContentEditable;
}

/**
 * Check if a modifier key matches the event.
 * 'mod' is a special modifier that maps to 'ctrl' on Windows/Linux and 'meta' on Mac.
 */
function checkModifier(modifier: ModifierKey, event: KeyboardEvent): boolean {
  switch (modifier) {
    case 'ctrl':
      return event.ctrlKey;
    case 'alt':
      return event.altKey;
    case 'shift':
      return event.shiftKey;
    case 'meta':
      return event.metaKey;
    case 'mod':
      // Use metaKey on Mac, ctrlKey elsewhere
      return typeof navigator !== 'undefined' &&
        navigator.platform.toLowerCase().includes('mac')
        ? event.metaKey
        : event.ctrlKey;
    default:
      return false;
  }
}

/**
 * Hook for handling multiple keyboard shortcuts.
 *
 * @param shortcuts - Array of shortcut configurations
 * @param options - Configuration options
 *
 * @example
 * function CommandPalette() {
 *   const [isOpen, setIsOpen] = useState(false);
 *
 *   useKeyboardShortcuts([
 *     {
 *       key: 'k',
 *       modifiers: ['mod'],
 *       handler: () => setIsOpen(true),
 *       description: 'Open command palette',
 *     },
 *     {
 *       key: 'Escape',
 *       handler: () => setIsOpen(false),
 *       description: 'Close command palette',
 *     },
 *   ]);
 *
 *   return isOpen ? <CommandPaletteModal /> : null;
 * }
 */
export function useKeyboardShortcuts(
  shortcuts: KeyboardShortcut[],
  options: UseKeyboardShortcutsOptions = {}
): void {
  const { enabled = true, eventType = 'keydown', target = null } = options;

  // Store shortcuts in a ref to avoid recreating the handler
  const shortcutsRef = useRef(shortcuts);
  useEffect(() => {
    shortcutsRef.current = shortcuts;
  }, [shortcuts]);

  useEffect(() => {
    if (!enabled) return;

    const targetElement = target ?? (typeof document !== 'undefined' ? document : null);
    if (!targetElement) return;

    const handleKeyEvent = (event: Event) => {
      if (!(event instanceof KeyboardEvent)) return;

      const isInInput = isInputElement(event.target);

      for (const shortcut of shortcutsRef.current) {
        // Check enabledIn condition
        if (shortcut.enabledIn === 'inputs' && !isInInput) continue;
        if (shortcut.enabledIn === 'non-inputs' && isInInput) continue;
        if (shortcut.enabledIn === undefined && isInInput) continue; // Default: non-inputs

        // Check key match (case-insensitive for letters)
        const keyMatches =
          event.key.toLowerCase() === shortcut.key.toLowerCase() ||
          event.code.toLowerCase() === shortcut.key.toLowerCase();

        if (!keyMatches) continue;

        // Check all required modifiers are pressed
        const modifiers = shortcut.modifiers ?? [];
        const allModifiersMatch = modifiers.every((mod) =>
          checkModifier(mod, event)
        );

        // Check no extra modifiers are pressed (except the ones specified)
        const hasExtraModifiers =
          (event.ctrlKey && !modifiers.includes('ctrl') && !modifiers.includes('mod')) ||
          (event.altKey && !modifiers.includes('alt')) ||
          (event.shiftKey && !modifiers.includes('shift')) ||
          (event.metaKey && !modifiers.includes('meta') && !modifiers.includes('mod'));

        if (!allModifiersMatch || hasExtraModifiers) continue;

        // Match found - trigger handler
        if (shortcut.preventDefault !== false) {
          event.preventDefault();
        }
        if (shortcut.stopPropagation) {
          event.stopPropagation();
        }

        shortcut.handler(event);
        return; // Only trigger first matching shortcut
      }
    };

    targetElement.addEventListener(eventType, handleKeyEvent as EventListener);
    return () => {
      targetElement.removeEventListener(eventType, handleKeyEvent as EventListener);
    };
  }, [enabled, eventType, target]);
}

/**
 * Hook for handling a single keyboard shortcut.
 * Simpler API when you only need one shortcut.
 *
 * @param key - The key to listen for
 * @param handler - Callback when shortcut is triggered
 * @param modifiers - Optional modifier keys
 * @param options - Additional options
 *
 * @example
 * function SearchInput() {
 *   const inputRef = useRef<HTMLInputElement>(null);
 *
 *   // Focus search on Cmd/Ctrl+K
 *   useKeyboardShortcut('k', () => inputRef.current?.focus(), ['mod']);
 *
 *   return <input ref={inputRef} placeholder="Search..." />;
 * }
 */
export function useKeyboardShortcut(
  key: string,
  handler: (event: KeyboardEvent) => void,
  modifiers?: ModifierKey[],
  options?: Omit<UseKeyboardShortcutsOptions, 'shortcuts'> & {
    preventDefault?: boolean;
    enabledIn?: 'all' | 'inputs' | 'non-inputs';
  }
): void {
  const shortcuts = useMemo(
    () => [
      {
        key,
        modifiers,
        handler,
        preventDefault: options?.preventDefault,
        enabledIn: options?.enabledIn,
      },
    ],
    [key, modifiers, handler, options?.preventDefault, options?.enabledIn]
  );

  useKeyboardShortcuts(shortcuts, options);
}

/**
 * Hook that tracks if a specific key is currently pressed.
 *
 * @param key - The key to track
 * @returns Whether the key is currently pressed
 *
 * @example
 * function DragHandler() {
 *   const isShiftPressed = useKeyPress('Shift');
 *
 *   return (
 *     <div onDrag={(e) => {
 *       if (isShiftPressed) {
 *         // Constrain to axis
 *       }
 *     }}>
 *       Hold Shift to constrain drag
 *     </div>
 *   );
 * }
 */
export function useKeyPress(key: string): boolean {
  const pressedRef = useRef(false);
  const [isPressed, setIsPressed] = useState(false);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() === key.toLowerCase() && !pressedRef.current) {
        pressedRef.current = true;
        setIsPressed(true);
      }
    };

    const handleKeyUp = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() === key.toLowerCase()) {
        pressedRef.current = false;
        setIsPressed(false);
      }
    };

    // Reset on window blur (key might be released while window is not focused)
    const handleBlur = () => {
      pressedRef.current = false;
      setIsPressed(false);
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('keyup', handleKeyUp);
    window.addEventListener('blur', handleBlur);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('keyup', handleKeyUp);
      window.removeEventListener('blur', handleBlur);
    };
  }, [key]);

  return isPressed;
}

// Need to import useState for useKeyPress
import { useState } from 'react';

/**
 * Hook that returns a formatted string for displaying keyboard shortcuts.
 * Automatically adjusts for Mac vs Windows/Linux.
 *
 * @param modifiers - Array of modifier keys
 * @param key - The main key
 * @returns Formatted shortcut string
 *
 * @example
 * function ShortcutHint() {
 *   const shortcut = useShortcutDisplay(['mod', 'shift'], 'K');
 *   // Returns "⌘⇧K" on Mac, "Ctrl+Shift+K" on Windows
 *
 *   return <span className="text-muted">{shortcut}</span>;
 * }
 */
export function useShortcutDisplay(modifiers: ModifierKey[], key: string): string {
  const isMac = useMemo(
    () =>
      typeof navigator !== 'undefined' &&
      navigator.platform.toLowerCase().includes('mac'),
    []
  );

  return useMemo(() => {
    const modifierSymbols: Record<ModifierKey, string> = isMac
      ? {
          mod: '⌘',
          ctrl: '⌃',
          alt: '⌥',
          shift: '⇧',
          meta: '⌘',
        }
      : {
          mod: 'Ctrl',
          ctrl: 'Ctrl',
          alt: 'Alt',
          shift: 'Shift',
          meta: 'Win',
        };

    const modifierStrings = modifiers.map((m) => modifierSymbols[m]);
    const separator = isMac ? '' : '+';

    return [...modifierStrings, key.toUpperCase()].join(separator);
  }, [modifiers, key, isMac]);
}

/**
 * Predefined common shortcuts for consistency across the app.
 */
export const COMMON_SHORTCUTS = {
  SAVE: { key: 's', modifiers: ['mod'] as ModifierKey[] },
  UNDO: { key: 'z', modifiers: ['mod'] as ModifierKey[] },
  REDO: { key: 'z', modifiers: ['mod', 'shift'] as ModifierKey[] },
  SEARCH: { key: 'k', modifiers: ['mod'] as ModifierKey[] },
  COMMAND_PALETTE: { key: 'p', modifiers: ['mod', 'shift'] as ModifierKey[] },
  NEW: { key: 'n', modifiers: ['mod'] as ModifierKey[] },
  CLOSE: { key: 'w', modifiers: ['mod'] as ModifierKey[] },
  ESCAPE: { key: 'Escape', modifiers: [] as ModifierKey[] },
  ENTER: { key: 'Enter', modifiers: [] as ModifierKey[] },
  DELETE: { key: 'Backspace', modifiers: [] as ModifierKey[] },
} as const;
