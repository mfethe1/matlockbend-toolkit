/**
 * @fileoverview Test Utilities and Helpers
 *
 * Provides wrapper components, render utilities, and common test helpers.
 * Re-exports testing-library utilities with custom configuration.
 *
 * @module __tests__/utils/test-utils
 *
 * @example
 * import { render, screen, userEvent, waitForLoadingToFinish } from '@/__tests__/utils/test-utils';
 *
 * test('renders component', async () => {
 *   render(<MyComponent />);
 *   await waitForLoadingToFinish();
 *   expect(screen.getByText('Hello')).toBeInTheDocument();
 * });
 */

import React, { ReactElement, ReactNode } from 'react';
import { render, RenderOptions, RenderResult, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SessionProvider } from 'next-auth/react';
import { axe, toHaveNoViolations } from 'jest-axe';

// Extend Jest matchers with accessibility matchers
expect.extend(toHaveNoViolations);

// Re-export everything from testing-library
export * from '@testing-library/react';
export { userEvent };

/**
 * Mock session data
 */
export const mockSession = {
  user: {
    id: 'user-123',
    email: 'test@example.com',
    name: 'Test User',
  },
  expires: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
};

/**
 * All providers wrapper for tests
 */
interface AllProvidersProps {
  children: ReactNode;
  session?: typeof mockSession | null;
}

function AllProviders({ children, session = mockSession }: AllProvidersProps) {
  return (
    <SessionProvider session={session}>
      {children}
    </SessionProvider>
  );
}

/**
 * Custom render with providers
 */
interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  session?: typeof mockSession | null;
}

function customRender(
  ui: ReactElement,
  options: CustomRenderOptions = {}
): RenderResult & { user: ReturnType<typeof userEvent.setup> } {
  const { session, ...renderOptions } = options;

  const user = userEvent.setup();

  const Wrapper = ({ children }: { children: ReactNode }) => (
    <AllProviders session={session}>{children}</AllProviders>
  );

  return {
    user,
    ...render(ui, { wrapper: Wrapper, ...renderOptions }),
  };
}

// Override default render
export { customRender as render };

/**
 * Wait for loading states to finish
 */
export async function waitForLoadingToFinish(): Promise<void> {
  await waitFor(
    () => {
      const loaders = screen.queryAllByRole('progressbar');
      const spinners = screen.queryAllByTestId('loading-spinner');
      const skeletons = screen.queryAllByTestId('skeleton');

      if (loaders.length > 0 || spinners.length > 0 || skeletons.length > 0) {
        throw new Error('Still loading');
      }
    },
    { timeout: 5000 }
  );
}

/**
 * Wait for element to be removed
 */
export async function waitForElementToBeRemoved(
  callback: () => HTMLElement | null
): Promise<void> {
  await waitFor(() => {
    expect(callback()).not.toBeInTheDocument();
  });
}

/**
 * Fill form fields by label
 */
export async function fillFormByLabel(
  user: ReturnType<typeof userEvent.setup>,
  fields: Record<string, string>
): Promise<void> {
  for (const [label, value] of Object.entries(fields)) {
    const input = screen.getByLabelText(new RegExp(label, 'i'));
    await user.clear(input);
    await user.type(input, value);
  }
}

/**
 * Fill form fields by placeholder
 */
export async function fillFormByPlaceholder(
  user: ReturnType<typeof userEvent.setup>,
  fields: Record<string, string>
): Promise<void> {
  for (const [placeholder, value] of Object.entries(fields)) {
    const input = screen.getByPlaceholderText(new RegExp(placeholder, 'i'));
    await user.clear(input);
    await user.type(input, value);
  }
}

/**
 * Submit form by button text
 */
export async function submitForm(
  user: ReturnType<typeof userEvent.setup>,
  buttonText: string | RegExp = /submit/i
): Promise<void> {
  const button = screen.getByRole('button', { name: buttonText });
  await user.click(button);
}

/**
 * Select option in a select element
 */
export async function selectOption(
  user: ReturnType<typeof userEvent.setup>,
  selectLabel: string | RegExp,
  optionText: string
): Promise<void> {
  const select = screen.getByLabelText(selectLabel);
  await user.selectOptions(select, optionText);
}

/**
 * Toggle a switch or checkbox
 */
export async function toggleSwitch(
  user: ReturnType<typeof userEvent.setup>,
  label: string | RegExp
): Promise<void> {
  const switchElement = screen.getByRole('switch', { name: label }) ||
    screen.getByRole('checkbox', { name: label });
  await user.click(switchElement);
}

/**
 * Assert toast message appears
 */
export async function expectToast(message: string | RegExp): Promise<void> {
  await waitFor(() => {
    expect(screen.getByText(message)).toBeInTheDocument();
  });
}

/**
 * Assert no accessibility violations using jest-axe
 *
 * @example
 * test('has no accessibility violations', async () => {
 *   const { container } = render(<MyComponent />);
 *   await expectNoA11yViolations(container);
 * });
 */
export async function expectNoA11yViolations(
  container: HTMLElement,
  options?: Parameters<typeof axe>[1]
): Promise<void> {
  const results = await axe(container, options);
  expect(results).toHaveNoViolations();
}

/**
 * Mock window.matchMedia for responsive tests
 */
export function mockMatchMedia(matches: boolean): void {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: jest.fn().mockImplementation((query) => ({
      matches,
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    })),
  });
}

/**
 * Mock IntersectionObserver
 */
export function mockIntersectionObserver(): void {
  const mockIntersectionObserver = jest.fn();
  mockIntersectionObserver.mockReturnValue({
    observe: jest.fn(),
    unobserve: jest.fn(),
    disconnect: jest.fn(),
  });
  window.IntersectionObserver = mockIntersectionObserver as unknown as typeof IntersectionObserver;
}

/**
 * Mock ResizeObserver
 */
export function mockResizeObserver(): void {
  const mockResizeObserver = jest.fn();
  mockResizeObserver.mockReturnValue({
    observe: jest.fn(),
    unobserve: jest.fn(),
    disconnect: jest.fn(),
  });
  window.ResizeObserver = mockResizeObserver as unknown as typeof ResizeObserver;
}

/**
 * Create a deferred promise for testing async flows
 */
export function createDeferred<T>(): {
  promise: Promise<T>;
  resolve: (value: T) => void;
  reject: (error: Error) => void;
} {
  let resolve: (value: T) => void = () => {};
  let reject: (error: Error) => void = () => {};

  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });

  return { promise, resolve, reject };
}

/**
 * Flush all pending promises
 */
export async function flushPromises(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 0));
}

/**
 * Advance timers and flush promises
 */
export async function advanceTimersAndFlush(ms: number): Promise<void> {
  jest.advanceTimersByTime(ms);
  await flushPromises();
}
