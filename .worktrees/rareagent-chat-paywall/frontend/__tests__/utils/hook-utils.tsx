/**
 * @fileoverview Hook Testing Utilities
 *
 * Provides utilities for testing React hooks in isolation.
 *
 * @module __tests__/utils/hook-utils
 *
 * @example
 * import { renderHook, act } from '@/__tests__/utils/hook-utils';
 *
 * test('useCounter increments', () => {
 *   const { result } = renderHook(() => useCounter());
 *
 *   act(() => {
 *     result.current.increment();
 *   });
 *
 *   expect(result.current.count).toBe(1);
 * });
 */

import React, { ReactNode } from 'react';
import { renderHook, act, RenderHookResult, RenderHookOptions } from '@testing-library/react';
import { SessionProvider } from 'next-auth/react';

// Re-export testing-library hook utilities
export { renderHook, act } from '@testing-library/react';

/**
 * Mock session for hook tests
 */
export const mockHookSession = {
  user: {
    id: 'user-123',
    email: 'test@example.com',
    name: 'Test User',
  },
  expires: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
};

/**
 * Wrapper with providers for hook tests
 */
interface HookWrapperProps {
  children: ReactNode;
}

function HookWrapper({ children }: HookWrapperProps) {
  return (
    <SessionProvider session={mockHookSession}>
      {children}
    </SessionProvider>
  );
}

/**
 * Render hook with providers
 */
export function renderHookWithProviders<TResult, TProps>(
  hook: (props: TProps) => TResult,
  options?: Omit<RenderHookOptions<TProps>, 'wrapper'>
): RenderHookResult<TResult, TProps> {
  return renderHook(hook, {
    wrapper: HookWrapper,
    ...options,
  });
}

/**
 * Wait for hook to update
 */
export async function waitForHookUpdate<T>(
  result: { current: T },
  predicate: (value: T) => boolean,
  timeout = 5000
): Promise<void> {
  const startTime = Date.now();

  while (!predicate(result.current)) {
    if (Date.now() - startTime > timeout) {
      throw new Error('Timeout waiting for hook update');
    }
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
}

/**
 * Test async hook with loading state
 */
export async function testAsyncHook<T extends { isLoading: boolean }>(
  result: { current: T }
): Promise<void> {
  // Initially loading
  expect(result.current.isLoading).toBe(true);

  // Wait for loading to finish
  await waitForHookUpdate(result, (value) => !value.isLoading);

  expect(result.current.isLoading).toBe(false);
}

/**
 * Create a mock hook state setter
 */
export function createMockSetter<T>(): [T | undefined, jest.Mock<void, [T | ((prev: T) => T)]>] {
  let value: T | undefined;
  const setter = jest.fn((newValue: T | ((prev: T) => T)) => {
    if (typeof newValue === 'function') {
      value = (newValue as (prev: T) => T)(value as T);
    } else {
      value = newValue;
    }
  });

  return [value, setter];
}

/**
 * Mock hook return value
 */
export function mockHookReturnValue<T>(values: Partial<T>): T {
  return values as T;
}

/**
 * Test hook error handling
 */
export async function testHookError<T extends { error: Error | null }>(
  result: { current: T },
  expectedErrorMessage?: string | RegExp
): Promise<void> {
  await waitForHookUpdate(result, (value) => value.error !== null);

  expect(result.current.error).not.toBeNull();

  if (expectedErrorMessage) {
    if (typeof expectedErrorMessage === 'string') {
      expect(result.current.error?.message).toBe(expectedErrorMessage);
    } else {
      expect(result.current.error?.message).toMatch(expectedErrorMessage);
    }
  }
}

/**
 * Test hook success data
 */
export async function testHookSuccess<T extends { data: unknown; isLoading: boolean }>(
  result: { current: T },
  expectedData?: unknown
): Promise<void> {
  await waitForHookUpdate(result, (value) => !value.isLoading && value.data !== null);

  expect(result.current.isLoading).toBe(false);

  if (expectedData !== undefined) {
    expect(result.current.data).toEqual(expectedData);
  }
}

/**
 * Create an act wrapper that handles async operations
 */
export async function actAsync(callback: () => Promise<void>): Promise<void> {
  await act(async () => {
    await callback();
    // Flush microtasks
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

/**
 * Mock a hook dependency
 */
export function mockHookDependency<T>(
  module: string,
  hookName: string,
  implementation: () => T
): jest.Mock {
  const mock = jest.fn(implementation);
  jest.mock(module, () => ({
    ...jest.requireActual(module),
    [hookName]: mock,
  }));
  return mock;
}

/**
 * Test hook re-render behavior
 */
export function testHookRerender<TResult, TProps>(
  renderResult: RenderHookResult<TResult, TProps>,
  newProps: TProps,
  expectation: (result: TResult) => void
): void {
  renderResult.rerender(newProps);
  expectation(renderResult.result.current);
}

/**
 * Test hook cleanup
 */
export function testHookCleanup<TResult>(
  renderResult: RenderHookResult<TResult, unknown>,
  cleanupCheck: () => void
): void {
  renderResult.unmount();
  cleanupCheck();
}

/**
 * Utility to test hooks that depend on timers
 */
export function setupTimerMocks(): {
  advanceTimers: (ms: number) => Promise<void>;
  cleanup: () => void;
} {
  jest.useFakeTimers();

  return {
    advanceTimers: async (ms: number) => {
      await act(async () => {
        jest.advanceTimersByTime(ms);
        await Promise.resolve();
      });
    },
    cleanup: () => {
      jest.useRealTimers();
    },
  };
}
