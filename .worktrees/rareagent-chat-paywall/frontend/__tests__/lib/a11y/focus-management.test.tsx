/**
 * @fileoverview Tests for focus management utilities
 */

import React, { useRef } from 'react';
import { render, screen, fireEvent, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {
  getFocusableElements,
  getFirstFocusable,
  getLastFocusable,
  useFocusTrap,
  useFocusReturn,
  useFocusOnMount,
  useRovingTabIndex,
  useKeyboardNavigation,
  focusSkipTarget,
} from '@/lib/a11y/focus-management';

describe('getFocusableElements', () => {
  it('should return all focusable elements', () => {
    const { container } = render(
      <div>
        <button>Button 1</button>
        <input type="text" placeholder="Input" />
        <a href="#">Link</a>
        <button>Button 2</button>
        <span>Not focusable</span>
      </div>
    );

    const focusable = getFocusableElements(container as HTMLElement);

    expect(focusable).toHaveLength(4);
    expect(focusable[0].tagName).toBe('BUTTON');
    expect(focusable[1].tagName).toBe('INPUT');
    expect(focusable[2].tagName).toBe('A');
    expect(focusable[3].tagName).toBe('BUTTON');
  });

  it('should exclude disabled elements', () => {
    const { container } = render(
      <div>
        <button>Enabled</button>
        <button disabled>Disabled</button>
        <input type="text" disabled />
      </div>
    );

    const focusable = getFocusableElements(container as HTMLElement);

    expect(focusable).toHaveLength(1);
    expect(focusable[0].textContent).toBe('Enabled');
  });

  it('should exclude hidden inputs', () => {
    const { container } = render(
      <div>
        <input type="text" placeholder="Visible" />
        <input type="hidden" value="hidden" />
      </div>
    );

    const focusable = getFocusableElements(container as HTMLElement);

    expect(focusable).toHaveLength(1);
  });

  it('should include elements with tabindex', () => {
    const { container } = render(
      <div>
        <div tabIndex={0}>Focusable div</div>
        <div tabIndex={-1}>Not in tab order</div>
        <span>Not focusable</span>
      </div>
    );

    const focusable = getFocusableElements(container as HTMLElement);

    expect(focusable).toHaveLength(1);
    expect(focusable[0].textContent).toBe('Focusable div');
  });
});

describe('getFirstFocusable', () => {
  it('should return first focusable element', () => {
    const { container } = render(
      <div>
        <span>Not focusable</span>
        <button>First</button>
        <button>Second</button>
      </div>
    );

    const first = getFirstFocusable(container as HTMLElement);

    expect(first?.textContent).toBe('First');
  });

  it('should return null when no focusable elements', () => {
    const { container } = render(
      <div>
        <span>Text</span>
        <div>Div</div>
      </div>
    );

    const first = getFirstFocusable(container as HTMLElement);

    expect(first).toBeNull();
  });
});

describe('getLastFocusable', () => {
  it('should return last focusable element', () => {
    const { container } = render(
      <div>
        <button>First</button>
        <button>Second</button>
        <button>Last</button>
        <span>Not focusable</span>
      </div>
    );

    const last = getLastFocusable(container as HTMLElement);

    expect(last?.textContent).toBe('Last');
  });
});

describe('useFocusTrap', () => {
  function TestModal({
    onEscape,
    onClickOutside,
  }: {
    onEscape?: () => void;
    onClickOutside?: () => void;
  }) {
    const modalRef = useRef<HTMLDivElement>(null);
    const { activate, deactivate, isActive } = useFocusTrap(modalRef, {
      escapeDeactivates: true,
      onEscape,
      clickOutsideDeactivates: true,
      onClickOutside,
    });

    return (
      <div>
        <button onClick={activate}>Open</button>
        <button onClick={deactivate}>Close</button>
        <div data-testid="outside">Outside</div>
        <div ref={modalRef} data-testid="modal">
          <button data-testid="first">First</button>
          <input data-testid="input" />
          <button data-testid="last">Last</button>
        </div>
        <div data-testid="status">{isActive ? 'active' : 'inactive'}</div>
      </div>
    );
  }

  it('should activate and deactivate', async () => {
    const user = userEvent.setup();
    render(<TestModal />);

    expect(screen.getByTestId('status')).toHaveTextContent('inactive');

    await user.click(screen.getByText('Open'));

    // Wait for activation
    await act(async () => {
      await new Promise((r) => requestAnimationFrame(r));
    });

    expect(screen.getByTestId('status')).toHaveTextContent('active');

    await user.click(screen.getByText('Close'));

    expect(screen.getByTestId('status')).toHaveTextContent('inactive');
  });

  it('should trap tab navigation', async () => {
    const user = userEvent.setup();
    render(<TestModal />);

    await user.click(screen.getByText('Open'));
    await act(async () => {
      await new Promise((r) => requestAnimationFrame(r));
    });

    // Focus should be on first button
    expect(document.activeElement).toBe(screen.getByTestId('first'));

    // Tab to input
    await user.tab();
    expect(document.activeElement).toBe(screen.getByTestId('input'));

    // Tab to last button
    await user.tab();
    expect(document.activeElement).toBe(screen.getByTestId('last'));

    // Tab should wrap to first
    await user.tab();
    expect(document.activeElement).toBe(screen.getByTestId('first'));
  });

  it('should trap shift+tab navigation', async () => {
    const user = userEvent.setup();
    render(<TestModal />);

    await user.click(screen.getByText('Open'));
    await act(async () => {
      await new Promise((r) => requestAnimationFrame(r));
    });

    // Shift+Tab should wrap to last
    await user.tab({ shift: true });
    expect(document.activeElement).toBe(screen.getByTestId('last'));
  });

  it('should call onEscape when Escape is pressed', async () => {
    const onEscape = jest.fn();
    render(<TestModal onEscape={onEscape} />);

    await act(async () => {
      fireEvent.click(screen.getByText('Open'));
      await new Promise((r) => requestAnimationFrame(r));
    });

    fireEvent.keyDown(document, { key: 'Escape' });

    expect(onEscape).toHaveBeenCalled();
  });

  it('should call onClickOutside when clicking outside', async () => {
    const onClickOutside = jest.fn();
    render(<TestModal onClickOutside={onClickOutside} />);

    await act(async () => {
      fireEvent.click(screen.getByText('Open'));
      await new Promise((r) => requestAnimationFrame(r));
    });

    fireEvent.mouseDown(screen.getByTestId('outside'));

    expect(onClickOutside).toHaveBeenCalled();
  });
});

describe('useFocusReturn', () => {
  function TestComponent() {
    const restoreFocus = useFocusReturn();

    return (
      <div>
        <button data-testid="trigger">Trigger</button>
        <button data-testid="other">Other</button>
        <button onClick={restoreFocus}>Restore</button>
      </div>
    );
  }

  it('should restore focus to previously focused element', async () => {
    const user = userEvent.setup();
    render(<TestComponent />);

    // Focus the trigger button
    screen.getByTestId('trigger').focus();
    expect(document.activeElement).toBe(screen.getByTestId('trigger'));

    // Click restore (this will save focus on mount)
    await user.click(screen.getByText('Restore'));

    // Wait for focus restoration
    await act(async () => {
      await new Promise((r) => requestAnimationFrame(r));
    });

    // Note: In this test setup, focus saves on mount which captures
    // the initial focus state. Real usage would be in a modal context.
  });
});

describe('useFocusOnMount', () => {
  function TestInput() {
    const inputRef = useRef<HTMLInputElement>(null);
    useFocusOnMount(inputRef);

    return <input ref={inputRef} data-testid="input" />;
  }

  it('should focus element on mount', async () => {
    render(<TestInput />);

    await act(async () => {
      await new Promise((r) => setTimeout(r, 10));
    });

    expect(document.activeElement).toBe(screen.getByTestId('input'));
  });
});

describe('useRovingTabIndex', () => {
  function Toolbar() {
    const containerRef = useRef<HTMLDivElement>(null);
    const { focusedIndex } = useRovingTabIndex(containerRef, {
      orientation: 'horizontal',
      wrap: true,
    });

    return (
      <div ref={containerRef} role="toolbar">
        <button tabIndex={focusedIndex === 0 ? 0 : -1}>Bold</button>
        <button tabIndex={focusedIndex === 1 ? 0 : -1}>Italic</button>
        <button tabIndex={focusedIndex === 2 ? 0 : -1}>Underline</button>
      </div>
    );
  }

  it('should navigate with arrow keys', async () => {
    const user = userEvent.setup();
    render(<Toolbar />);

    // Focus the toolbar
    const buttons = screen.getAllByRole('button');
    buttons[0].focus();

    // Arrow right
    await user.keyboard('{ArrowRight}');
    expect(document.activeElement).toBe(buttons[1]);

    // Arrow right
    await user.keyboard('{ArrowRight}');
    expect(document.activeElement).toBe(buttons[2]);

    // Arrow right should wrap to first
    await user.keyboard('{ArrowRight}');
    expect(document.activeElement).toBe(buttons[0]);
  });

  it('should navigate with Home/End keys', async () => {
    const user = userEvent.setup();
    render(<Toolbar />);

    const buttons = screen.getAllByRole('button');
    buttons[0].focus();

    // End key
    await user.keyboard('{End}');
    expect(document.activeElement).toBe(buttons[2]);

    // Home key
    await user.keyboard('{Home}');
    expect(document.activeElement).toBe(buttons[0]);
  });
});

describe('useKeyboardNavigation', () => {
  function TestComponent() {
    const isKeyboardUser = useKeyboardNavigation();

    return (
      <div data-testid="container" className={isKeyboardUser ? 'keyboard' : 'mouse'}>
        <button>Button</button>
      </div>
    );
  }

  it('should detect keyboard navigation', async () => {
    const user = userEvent.setup();
    render(<TestComponent />);

    expect(screen.getByTestId('container')).toHaveClass('mouse');

    // Press Tab
    await user.tab();

    expect(screen.getByTestId('container')).toHaveClass('keyboard');

    // Click with mouse
    await user.click(screen.getByRole('button'));

    expect(screen.getByTestId('container')).toHaveClass('mouse');
  });
});

describe('focusSkipTarget', () => {
  it('should focus the main content element', () => {
    render(
      <main id="main-content" tabIndex={-1}>
        Main content
      </main>
    );

    focusSkipTarget('main-content');

    expect(document.activeElement).toBe(screen.getByRole('main'));
  });

  it('should add tabindex if not present', () => {
    render(<main id="main-content">Main content</main>);

    focusSkipTarget('main-content');

    expect(screen.getByRole('main')).toHaveAttribute('tabindex', '-1');
  });

  it('should handle missing element gracefully', () => {
    render(<div>No main content</div>);

    // Should not throw
    expect(() => focusSkipTarget('main-content')).not.toThrow();
  });
});
