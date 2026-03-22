/**
 * @fileoverview Tests for localStorage and sessionStorage hooks
 */

import { renderHook, act } from '@testing-library/react';
import {
  useLocalStorage,
  useSessionStorage,
  useLocalStorageExists,
  clearLocalStorage,
} from '@/lib/hooks/use-local-storage';

describe('useLocalStorage', () => {
  beforeEach(() => {
    localStorage.clear();
    jest.clearAllMocks();
  });

  it('should return initial value when key does not exist', () => {
    const { result } = renderHook(() =>
      useLocalStorage('test-key', 'default')
    );

    expect(result.current[0]).toBe('default');
  });

  it('should return stored value when key exists', () => {
    localStorage.setItem('existing-key', JSON.stringify('stored value'));

    const { result } = renderHook(() =>
      useLocalStorage('existing-key', 'default')
    );

    expect(result.current[0]).toBe('stored value');
  });

  it('should update localStorage and state when setValue is called', () => {
    const { result } = renderHook(() =>
      useLocalStorage('update-key', 'initial')
    );

    act(() => {
      result.current[1]('updated');
    });

    expect(result.current[0]).toBe('updated');
    expect(JSON.parse(localStorage.getItem('update-key')!)).toBe('updated');
  });

  it('should support function updates', () => {
    const { result } = renderHook(() =>
      useLocalStorage('counter', 0)
    );

    act(() => {
      result.current[1]((prev) => prev + 1);
    });

    expect(result.current[0]).toBe(1);

    act(() => {
      result.current[1]((prev) => prev + 5);
    });

    expect(result.current[0]).toBe(6);
  });

  it('should remove value from localStorage when removeValue is called', () => {
    localStorage.setItem('remove-key', JSON.stringify('value'));

    const { result } = renderHook(() =>
      useLocalStorage('remove-key', 'default')
    );

    expect(result.current[0]).toBe('value');

    act(() => {
      result.current[2](); // removeValue
    });

    expect(result.current[0]).toBe('default');
    expect(localStorage.getItem('remove-key')).toBeNull();
  });

  it('should handle complex objects', () => {
    const initialValue = { name: 'Test', items: [1, 2, 3], nested: { a: 1 } };

    const { result } = renderHook(() =>
      useLocalStorage('object-key', initialValue)
    );

    expect(result.current[0]).toEqual(initialValue);

    act(() => {
      result.current[1]({ ...initialValue, name: 'Updated' });
    });

    expect(result.current[0].name).toBe('Updated');
    expect(JSON.parse(localStorage.getItem('object-key')!).name).toBe('Updated');
  });

  it('should handle arrays', () => {
    const { result } = renderHook(() =>
      useLocalStorage<string[]>('array-key', [])
    );

    act(() => {
      result.current[1](['a', 'b', 'c']);
    });

    expect(result.current[0]).toEqual(['a', 'b', 'c']);
  });

  it('should sync across tabs via storage event', () => {
    const { result } = renderHook(() =>
      useLocalStorage('sync-key', 'initial', { syncTabs: true })
    );

    // Simulate storage event from another tab
    act(() => {
      const event = new StorageEvent('storage', {
        key: 'sync-key',
        newValue: JSON.stringify('from-other-tab'),
        storageArea: localStorage,
      });
      window.dispatchEvent(event);
    });

    expect(result.current[0]).toBe('from-other-tab');
  });

  it('should handle storage event with null (removal)', () => {
    localStorage.setItem('sync-remove-key', JSON.stringify('value'));

    const { result } = renderHook(() =>
      useLocalStorage('sync-remove-key', 'default', { syncTabs: true })
    );

    expect(result.current[0]).toBe('value');

    // Simulate removal from another tab
    act(() => {
      const event = new StorageEvent('storage', {
        key: 'sync-remove-key',
        newValue: null,
        storageArea: localStorage,
      });
      window.dispatchEvent(event);
    });

    expect(result.current[0]).toBe('default');
  });

  it('should use custom serializer and deserializer', () => {
    const serializer = (value: Date) => value.toISOString();
    const deserializer = (value: string) => new Date(value);

    const date = new Date('2024-01-15T12:00:00Z');

    const { result } = renderHook(() =>
      useLocalStorage<Date>('date-key', date, { serializer, deserializer })
    );

    act(() => {
      result.current[1](new Date('2024-06-15T12:00:00Z'));
    });

    expect(result.current[0].toISOString()).toBe('2024-06-15T12:00:00.000Z');
    expect(localStorage.getItem('date-key')).toBe('2024-06-15T12:00:00.000Z');
  });

  it('should call onError callback on error', () => {
    const onError = jest.fn();

    // Create invalid JSON in localStorage
    localStorage.setItem('error-key', 'invalid json {');

    renderHook(() =>
      useLocalStorage('error-key', 'default', { onError })
    );

    expect(onError).toHaveBeenCalled();
  });

  it('should not sync when syncTabs is false', () => {
    const { result } = renderHook(() =>
      useLocalStorage('no-sync-key', 'initial', { syncTabs: false })
    );

    // Simulate storage event
    act(() => {
      const event = new StorageEvent('storage', {
        key: 'no-sync-key',
        newValue: JSON.stringify('from-other-tab'),
        storageArea: localStorage,
      });
      window.dispatchEvent(event);
    });

    // Should not change
    expect(result.current[0]).toBe('initial');
  });
});

describe('useSessionStorage', () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it('should return initial value when key does not exist', () => {
    const { result } = renderHook(() =>
      useSessionStorage('session-key', 'default')
    );

    expect(result.current[0]).toBe('default');
  });

  it('should persist value in sessionStorage', () => {
    const { result } = renderHook(() =>
      useSessionStorage('session-key', 'initial')
    );

    act(() => {
      result.current[1]('updated');
    });

    expect(result.current[0]).toBe('updated');
    expect(JSON.parse(sessionStorage.getItem('session-key')!)).toBe('updated');
  });

  it('should remove value from sessionStorage', () => {
    const { result } = renderHook(() =>
      useSessionStorage('session-remove-key', 'default')
    );

    act(() => {
      result.current[1]('value');
    });

    expect(sessionStorage.getItem('session-remove-key')).not.toBeNull();

    act(() => {
      result.current[2](); // removeValue
    });

    expect(result.current[0]).toBe('default');
    expect(sessionStorage.getItem('session-remove-key')).toBeNull();
  });
});

describe('useLocalStorageExists', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('should return false when key does not exist', () => {
    const { result } = renderHook(() =>
      useLocalStorageExists('nonexistent-key')
    );

    expect(result.current).toBe(false);
  });

  it('should return true when key exists', () => {
    localStorage.setItem('existing-key', 'value');

    const { result } = renderHook(() =>
      useLocalStorageExists('existing-key')
    );

    expect(result.current).toBe(true);
  });

  it('should update when storage event fires', () => {
    const { result } = renderHook(() =>
      useLocalStorageExists('dynamic-key')
    );

    expect(result.current).toBe(false);

    // Simulate key being added
    act(() => {
      const event = new StorageEvent('storage', {
        key: 'dynamic-key',
        newValue: 'value',
      });
      window.dispatchEvent(event);
    });

    expect(result.current).toBe(true);

    // Simulate key being removed
    act(() => {
      const event = new StorageEvent('storage', {
        key: 'dynamic-key',
        newValue: null,
      });
      window.dispatchEvent(event);
    });

    expect(result.current).toBe(false);
  });
});

describe('clearLocalStorage', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('should clear all localStorage when no prefix provided', () => {
    localStorage.setItem('key1', 'value1');
    localStorage.setItem('key2', 'value2');
    localStorage.setItem('prefix_key', 'value3');

    clearLocalStorage();

    expect(localStorage.length).toBe(0);
  });

  it('should only clear keys with matching prefix', () => {
    localStorage.setItem('cache_key1', 'value1');
    localStorage.setItem('cache_key2', 'value2');
    localStorage.setItem('other_key', 'value3');

    clearLocalStorage('cache_');

    expect(localStorage.getItem('cache_key1')).toBeNull();
    expect(localStorage.getItem('cache_key2')).toBeNull();
    expect(localStorage.getItem('other_key')).toBe('value3');
  });
});
