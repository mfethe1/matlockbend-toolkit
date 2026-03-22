/**
 * @fileoverview Local Storage Hook
 *
 * Provides hooks for persisting state in localStorage with
 * type safety, SSR support, and cross-tab synchronization.
 *
 * @module lib/hooks/use-local-storage
 */

import { useState, useEffect, useCallback, useMemo } from 'react';

/**
 * Options for useLocalStorage hook.
 */
export interface UseLocalStorageOptions<T> {
  /** Custom serializer function (default: JSON.stringify) */
  serializer?: (value: T) => string;
  /** Custom deserializer function (default: JSON.parse) */
  deserializer?: (value: string) => T;
  /** Whether to sync across tabs (default: true) */
  syncTabs?: boolean;
  /** Custom error handler */
  onError?: (error: Error) => void;
}

/**
 * Hook that persists state in localStorage with automatic syncing.
 * Safe for SSR - returns initial value until hydrated.
 *
 * @param key - The localStorage key
 * @param initialValue - Initial value if key doesn't exist
 * @param options - Configuration options
 * @returns Tuple of [value, setValue, removeValue]
 *
 * @example
 * function Preferences() {
 *   const [theme, setTheme, removeTheme] = useLocalStorage('theme', 'light');
 *   const [settings, setSettings] = useLocalStorage('settings', {
 *     notifications: true,
 *     language: 'en',
 *   });
 *
 *   return (
 *     <div>
 *       <select value={theme} onChange={(e) => setTheme(e.target.value)}>
 *         <option value="light">Light</option>
 *         <option value="dark">Dark</option>
 *       </select>
 *       <button onClick={removeTheme}>Reset Theme</button>
 *     </div>
 *   );
 * }
 */
export function useLocalStorage<T>(
  key: string,
  initialValue: T,
  options: UseLocalStorageOptions<T> = {}
): [T, (value: T | ((prev: T) => T)) => void, () => void] {
  const {
    serializer = JSON.stringify,
    deserializer = JSON.parse,
    syncTabs = true,
    onError,
  } = options;

  // Track if we've hydrated from localStorage
  const [isHydrated, setIsHydrated] = useState(false);

  // Get initial value from localStorage or use initialValue
  const readValue = useCallback((): T => {
    if (typeof window === 'undefined') {
      return initialValue;
    }

    try {
      const item = window.localStorage.getItem(key);
      if (item === null) {
        return initialValue;
      }
      return deserializer(item);
    } catch (error) {
      onError?.(error as Error);
      console.warn(`Error reading localStorage key "${key}":`, error);
      return initialValue;
    }
  }, [key, initialValue, deserializer, onError]);

  // State to store our value
  const [storedValue, setStoredValue] = useState<T>(initialValue);

  // Hydrate from localStorage on mount
  useEffect(() => {
    setStoredValue(readValue());
    setIsHydrated(true);
  }, [readValue]);

  // Return value wrapped to handle SSR
  const value = isHydrated ? storedValue : initialValue;

  // Setter function
  const setValue = useCallback(
    (valueOrFn: T | ((prev: T) => T)) => {
      try {
        // Handle function updates
        const newValue =
          valueOrFn instanceof Function ? valueOrFn(storedValue) : valueOrFn;

        // Save to localStorage
        if (typeof window !== 'undefined') {
          window.localStorage.setItem(key, serializer(newValue));

          // Dispatch storage event for cross-tab sync
          // (storage event only fires in other tabs by default)
          window.dispatchEvent(
            new StorageEvent('storage', {
              key,
              newValue: serializer(newValue),
              storageArea: window.localStorage,
            })
          );
        }

        setStoredValue(newValue);
      } catch (error) {
        onError?.(error as Error);
        console.warn(`Error setting localStorage key "${key}":`, error);
      }
    },
    [key, storedValue, serializer, onError]
  );

  // Remove function
  const removeValue = useCallback(() => {
    try {
      if (typeof window !== 'undefined') {
        window.localStorage.removeItem(key);

        window.dispatchEvent(
          new StorageEvent('storage', {
            key,
            newValue: null,
            storageArea: window.localStorage,
          })
        );
      }

      setStoredValue(initialValue);
    } catch (error) {
      onError?.(error as Error);
      console.warn(`Error removing localStorage key "${key}":`, error);
    }
  }, [key, initialValue, onError]);

  // Listen for changes in other tabs
  useEffect(() => {
    if (!syncTabs || typeof window === 'undefined') {
      return;
    }

    const handleStorageChange = (event: StorageEvent) => {
      if (event.key !== key || event.storageArea !== window.localStorage) {
        return;
      }

      try {
        if (event.newValue === null) {
          setStoredValue(initialValue);
        } else {
          setStoredValue(deserializer(event.newValue));
        }
      } catch (error) {
        onError?.(error as Error);
        console.warn(`Error syncing localStorage key "${key}":`, error);
      }
    };

    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, [key, initialValue, deserializer, syncTabs, onError]);

  return useMemo(
    () => [value, setValue, removeValue],
    [value, setValue, removeValue]
  );
}

/**
 * Hook for sessionStorage with the same API as useLocalStorage.
 * Data is cleared when the browser session ends.
 *
 * @param key - The sessionStorage key
 * @param initialValue - Initial value if key doesn't exist
 * @returns Tuple of [value, setValue, removeValue]
 *
 * @example
 * function FormWizard() {
 *   // Persist form state during session, clear on browser close
 *   const [formData, setFormData] = useSessionStorage('wizardForm', {
 *     step: 1,
 *     values: {},
 *   });
 *
 *   return <WizardStep data={formData} onUpdate={setFormData} />;
 * }
 */
export function useSessionStorage<T>(
  key: string,
  initialValue: T
): [T, (value: T | ((prev: T) => T)) => void, () => void] {
  const [isHydrated, setIsHydrated] = useState(false);

  const readValue = useCallback((): T => {
    if (typeof window === 'undefined') {
      return initialValue;
    }

    try {
      const item = window.sessionStorage.getItem(key);
      if (item === null) {
        return initialValue;
      }
      return JSON.parse(item);
    } catch (error) {
      console.warn(`Error reading sessionStorage key "${key}":`, error);
      return initialValue;
    }
  }, [key, initialValue]);

  const [storedValue, setStoredValue] = useState<T>(initialValue);

  useEffect(() => {
    setStoredValue(readValue());
    setIsHydrated(true);
  }, [readValue]);

  const value = isHydrated ? storedValue : initialValue;

  const setValue = useCallback(
    (valueOrFn: T | ((prev: T) => T)) => {
      try {
        const newValue =
          valueOrFn instanceof Function ? valueOrFn(storedValue) : valueOrFn;

        if (typeof window !== 'undefined') {
          window.sessionStorage.setItem(key, JSON.stringify(newValue));
        }

        setStoredValue(newValue);
      } catch (error) {
        console.warn(`Error setting sessionStorage key "${key}":`, error);
      }
    },
    [key, storedValue]
  );

  const removeValue = useCallback(() => {
    try {
      if (typeof window !== 'undefined') {
        window.sessionStorage.removeItem(key);
      }
      setStoredValue(initialValue);
    } catch (error) {
      console.warn(`Error removing sessionStorage key "${key}":`, error);
    }
  }, [key, initialValue]);

  return useMemo(
    () => [value, setValue, removeValue],
    [value, setValue, removeValue]
  );
}

/**
 * Hook to check if a localStorage key exists.
 *
 * @param key - The localStorage key to check
 * @returns Whether the key exists in localStorage
 *
 * @example
 * function OnboardingCheck() {
 *   const hasCompletedOnboarding = useLocalStorageExists('onboarding_complete');
 *
 *   if (!hasCompletedOnboarding) {
 *     return <OnboardingWizard />;
 *   }
 *
 *   return <Dashboard />;
 * }
 */
export function useLocalStorageExists(key: string): boolean {
  const [exists, setExists] = useState(false);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    setExists(window.localStorage.getItem(key) !== null);

    const handleStorage = (event: StorageEvent) => {
      if (event.key === key) {
        setExists(event.newValue !== null);
      }
    };

    window.addEventListener('storage', handleStorage);
    return () => window.removeEventListener('storage', handleStorage);
  }, [key]);

  return exists;
}

/**
 * Clear all items from localStorage with an optional prefix filter.
 *
 * @param prefix - Optional prefix to filter keys to clear
 *
 * @example
 * // Clear all localStorage
 * clearLocalStorage();
 *
 * // Clear only keys starting with 'cache_'
 * clearLocalStorage('cache_');
 */
export function clearLocalStorage(prefix?: string): void {
  if (typeof window === 'undefined') return;

  if (!prefix) {
    window.localStorage.clear();
    return;
  }

  const keysToRemove: string[] = [];
  for (let i = 0; i < window.localStorage.length; i++) {
    const key = window.localStorage.key(i);
    if (key && key.startsWith(prefix)) {
      keysToRemove.push(key);
    }
  }

  keysToRemove.forEach((key) => window.localStorage.removeItem(key));
}
