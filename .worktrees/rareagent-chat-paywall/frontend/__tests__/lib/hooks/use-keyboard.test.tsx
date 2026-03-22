/**
 * @fileoverview Tests for keyboard shortcuts hooks
 */

import { renderHook, act } from '@testing-library/react';
import {
  useKeyboardShortcuts,
  useKeyboardShortcut,
  useKeyPress,
  useShortcutDisplay,
  COMMON_SHORTCUTS,
} from '@/lib/hooks/use-keyboard';

// Helper to create keyboard events
function createKeyboardEvent(
  key: string,
  modifiers: { ctrl?: boolean; alt?: boolean; shift?: boolean; meta?: boolean } = {}
): KeyboardEvent {
  return new KeyboardEvent('keydown', {
    key,
    code: key.length === 1 ? `Key${key.toUpperCase()}` : key,
    ctrlKey: modifiers.ctrl ?? false,
    altKey: modifiers.alt ?? false,
    shiftKey: modifiers.shift ?? false,
    metaKey: modifiers.meta ?? false,
    bubbles: true,
    cancelable: true,
  });
}

describe('useKeyboardShortcuts', () => {
  it('should trigger handler for matching shortcut', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'k', modifiers: ['ctrl'], handler },
      ])
    );

    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { ctrl: true }));
    });

    expect(handler).toHaveBeenCalled();
  });

  it('should not trigger handler for non-matching shortcut', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'k', modifiers: ['ctrl'], handler },
      ])
    );

    // Wrong key
    act(() => {
      document.dispatchEvent(createKeyboardEvent('j', { ctrl: true }));
    });

    // Wrong modifier
    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { alt: true }));
    });

    // No modifier
    act(() => {
      document.dispatchEvent(createKeyboardEvent('k'));
    });

    expect(handler).not.toHaveBeenCalled();
  });

  it('should handle multiple shortcuts', () => {
    const handler1 = jest.fn();
    const handler2 = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'k', modifiers: ['ctrl'], handler: handler1 },
        { key: 's', modifiers: ['ctrl'], handler: handler2 },
      ])
    );

    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { ctrl: true }));
    });

    expect(handler1).toHaveBeenCalled();
    expect(handler2).not.toHaveBeenCalled();

    act(() => {
      document.dispatchEvent(createKeyboardEvent('s', { ctrl: true }));
    });

    expect(handler2).toHaveBeenCalled();
  });

  it('should handle Escape key without modifiers', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'Escape', handler, enabledIn: 'all' },
      ])
    );

    act(() => {
      document.dispatchEvent(createKeyboardEvent('Escape'));
    });

    expect(handler).toHaveBeenCalled();
  });

  it('should not trigger when disabled', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts(
        [{ key: 'k', modifiers: ['ctrl'], handler }],
        { enabled: false }
      )
    );

    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { ctrl: true }));
    });

    expect(handler).not.toHaveBeenCalled();
  });

  it('should not trigger in input elements by default', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'k', modifiers: ['ctrl'], handler },
      ])
    );

    // Create an input element
    const input = document.createElement('input');
    document.body.appendChild(input);
    input.focus();

    // Dispatch event with input as target
    const event = new KeyboardEvent('keydown', {
      key: 'k',
      ctrlKey: true,
      bubbles: true,
    });
    Object.defineProperty(event, 'target', { value: input });

    act(() => {
      document.dispatchEvent(event);
    });

    expect(handler).not.toHaveBeenCalled();

    document.body.removeChild(input);
  });

  it('should trigger in inputs when enabledIn is "all"', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'Escape', handler, enabledIn: 'all' },
      ])
    );

    const input = document.createElement('input');
    document.body.appendChild(input);

    const event = new KeyboardEvent('keydown', {
      key: 'Escape',
      bubbles: true,
    });
    Object.defineProperty(event, 'target', { value: input });

    act(() => {
      document.dispatchEvent(event);
    });

    expect(handler).toHaveBeenCalled();

    document.body.removeChild(input);
  });

  it('should handle shift modifier', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'k', modifiers: ['ctrl', 'shift'], handler },
      ])
    );

    // Without shift
    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { ctrl: true }));
    });
    expect(handler).not.toHaveBeenCalled();

    // With shift
    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { ctrl: true, shift: true }));
    });
    expect(handler).toHaveBeenCalled();
  });

  it('should prevent default when preventDefault is not false', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcuts([
        { key: 'k', modifiers: ['ctrl'], handler, preventDefault: true },
      ])
    );

    const event = createKeyboardEvent('k', { ctrl: true });
    const preventDefaultSpy = jest.spyOn(event, 'preventDefault');

    act(() => {
      document.dispatchEvent(event);
    });

    expect(preventDefaultSpy).toHaveBeenCalled();
  });
});

describe('useKeyboardShortcut', () => {
  it('should work for single shortcut', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcut('k', handler, ['ctrl'])
    );

    act(() => {
      document.dispatchEvent(createKeyboardEvent('k', { ctrl: true }));
    });

    expect(handler).toHaveBeenCalled();
  });

  it('should work without modifiers', () => {
    const handler = jest.fn();

    renderHook(() =>
      useKeyboardShortcut('Escape', handler, [], { enabledIn: 'all' })
    );

    act(() => {
      document.dispatchEvent(createKeyboardEvent('Escape'));
    });

    expect(handler).toHaveBeenCalled();
  });
});

describe('useKeyPress', () => {
  it('should return false initially', () => {
    const { result } = renderHook(() => useKeyPress('Shift'));

    expect(result.current).toBe(false);
  });

  it('should return true when key is pressed', () => {
    const { result } = renderHook(() => useKeyPress('Shift'));

    act(() => {
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Shift' }));
    });

    expect(result.current).toBe(true);
  });

  it('should return false when key is released', () => {
    const { result } = renderHook(() => useKeyPress('Shift'));

    act(() => {
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Shift' }));
    });

    expect(result.current).toBe(true);

    act(() => {
      document.dispatchEvent(new KeyboardEvent('keyup', { key: 'Shift' }));
    });

    expect(result.current).toBe(false);
  });

  it('should reset on window blur', () => {
    const { result } = renderHook(() => useKeyPress('Control'));

    act(() => {
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Control' }));
    });

    expect(result.current).toBe(true);

    act(() => {
      window.dispatchEvent(new Event('blur'));
    });

    expect(result.current).toBe(false);
  });

  it('should handle case-insensitive key matching', () => {
    const { result } = renderHook(() => useKeyPress('a'));

    act(() => {
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'A' }));
    });

    expect(result.current).toBe(true);
  });
});

describe('useShortcutDisplay', () => {
  const originalNavigator = window.navigator;

  afterEach(() => {
    Object.defineProperty(window, 'navigator', {
      value: originalNavigator,
      configurable: true,
    });
  });

  it('should format shortcuts for Mac', () => {
    Object.defineProperty(window, 'navigator', {
      value: { platform: 'MacIntel' },
      configurable: true,
    });

    const { result } = renderHook(() =>
      useShortcutDisplay(['mod', 'shift'], 'K')
    );

    expect(result.current).toBe('⌘⇧K');
  });

  it('should format shortcuts for Windows/Linux', () => {
    Object.defineProperty(window, 'navigator', {
      value: { platform: 'Win32' },
      configurable: true,
    });

    const { result } = renderHook(() =>
      useShortcutDisplay(['mod', 'shift'], 'K')
    );

    expect(result.current).toBe('Ctrl+Shift+K');
  });

  it('should handle single key without modifiers', () => {
    Object.defineProperty(window, 'navigator', {
      value: { platform: 'Win32' },
      configurable: true,
    });

    const { result } = renderHook(() =>
      useShortcutDisplay([], 'Escape')
    );

    expect(result.current).toBe('ESCAPE');
  });
});

describe('COMMON_SHORTCUTS', () => {
  it('should have expected shortcuts defined', () => {
    expect(COMMON_SHORTCUTS.SAVE).toEqual({ key: 's', modifiers: ['mod'] });
    expect(COMMON_SHORTCUTS.UNDO).toEqual({ key: 'z', modifiers: ['mod'] });
    expect(COMMON_SHORTCUTS.REDO).toEqual({ key: 'z', modifiers: ['mod', 'shift'] });
    expect(COMMON_SHORTCUTS.SEARCH).toEqual({ key: 'k', modifiers: ['mod'] });
    expect(COMMON_SHORTCUTS.COMMAND_PALETTE).toEqual({ key: 'p', modifiers: ['mod', 'shift'] });
    expect(COMMON_SHORTCUTS.ESCAPE).toEqual({ key: 'Escape', modifiers: [] });
  });
});
