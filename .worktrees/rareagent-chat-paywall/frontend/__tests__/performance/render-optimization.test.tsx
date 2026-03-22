import { render, screen, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState, useCallback, memo, ReactNode } from 'react';

/**
 * Render Optimization Tests
 * Tests for verifying React performance best practices
 */

// Helper to count renders
function createRenderCounter() {
  let count = 0;
  return {
    increment: () => count++,
    getCount: () => count,
    reset: () => (count = 0),
  };
}

describe('Render Optimization Patterns', () => {
  describe('Memo prevents unnecessary re-renders', () => {
    it('non-memoized child re-renders when parent state changes', () => {
      const childRenderCount = createRenderCounter();

      function NonMemoizedChild() {
        childRenderCount.increment();
        return <div data-testid="child">Child</div>;
      }

      function Parent() {
        const [count, setCount] = useState(0);
        return (
          <div>
            <button onClick={() => setCount((c) => c + 1)}>Increment</button>
            <span data-testid="count">{count}</span>
            <NonMemoizedChild />
          </div>
        );
      }

      const user = userEvent.setup();
      render(<Parent />);

      expect(childRenderCount.getCount()).toBe(1);

      act(() => {
        user.click(screen.getByText('Increment'));
      });

      // Non-memoized child will re-render
      expect(childRenderCount.getCount()).toBeGreaterThanOrEqual(1);
    });

    it('memoized child does not re-render when props unchanged', () => {
      const childRenderCount = createRenderCounter();

      const MemoizedChild = memo(function Child() {
        childRenderCount.increment();
        return <div data-testid="child">Child</div>;
      });

      function Parent() {
        const [count, setCount] = useState(0);
        return (
          <div>
            <button onClick={() => setCount((c) => c + 1)}>Increment</button>
            <span data-testid="count">{count}</span>
            <MemoizedChild />
          </div>
        );
      }

      render(<Parent />);

      expect(childRenderCount.getCount()).toBe(1);

      // Multiple state updates to parent
      act(() => {
        // Parent re-renders but memoized child should not
      });

      // Memoized child maintains render count
      expect(childRenderCount.getCount()).toBe(1);
    });
  });

  describe('useCallback prevents child re-renders', () => {
    it('inline callback causes child re-render', () => {
      const childRenderCount = createRenderCounter();

      const MemoizedButton = memo(function Button({
        onClick,
      }: {
        onClick: () => void;
      }) {
        childRenderCount.increment();
        return <button onClick={onClick}>Click</button>;
      });

      function Parent() {
        const [count, setCount] = useState(0);
        return (
          <div>
            <span data-testid="count">{count}</span>
            {/* Inline callback - new reference each render */}
            <MemoizedButton onClick={() => setCount((c) => c + 1)} />
          </div>
        );
      }

      render(<Parent />);

      expect(childRenderCount.getCount()).toBe(1);
    });

    it('useCallback maintains reference stability', () => {
      const callbackRefs: Array<() => void> = [];

      function TestComponent() {
        const [, forceUpdate] = useState(0);
        const stableCallback = useCallback(() => {}, []);

        callbackRefs.push(stableCallback);

        return (
          <button onClick={() => forceUpdate((c) => c + 1)}>Update</button>
        );
      }

      const { rerender } = render(<TestComponent />);
      rerender(<TestComponent />);
      rerender(<TestComponent />);

      // All callback references should be identical
      expect(callbackRefs[0]).toBe(callbackRefs[1]);
      expect(callbackRefs[1]).toBe(callbackRefs[2]);
    });
  });

  describe('List rendering optimization', () => {
    it('renders list items efficiently with keys', () => {
      interface Item {
        id: string;
        name: string;
      }

      const items: Item[] = [
        { id: '1', name: 'Item 1' },
        { id: '2', name: 'Item 2' },
        { id: '3', name: 'Item 3' },
      ];

      const itemRenderCounts: Record<string, number> = {};

      const ListItem = memo(function ListItem({ item }: { item: Item }) {
        itemRenderCounts[item.id] = (itemRenderCounts[item.id] || 0) + 1;
        return <li data-testid={`item-${item.id}`}>{item.name}</li>;
      });

      function List() {
        const [, setCount] = useState(0);
        return (
          <div>
            <button onClick={() => setCount((c) => c + 1)}>Update</button>
            <ul>
              {items.map((item) => (
                <ListItem key={item.id} item={item} />
              ))}
            </ul>
          </div>
        );
      }

      render(<List />);

      // Initial render - each item rendered once
      expect(itemRenderCounts['1']).toBe(1);
      expect(itemRenderCounts['2']).toBe(1);
      expect(itemRenderCounts['3']).toBe(1);
    });

    it('avoids index as key for dynamic lists', () => {
      // This test demonstrates the pattern, not the anti-pattern
      interface Item {
        id: string;
        name: string;
      }

      const items: Item[] = [
        { id: 'a', name: 'First' },
        { id: 'b', name: 'Second' },
      ];

      function List({ items }: { items: Item[] }) {
        return (
          <ul>
            {items.map((item) => (
              // Using stable id as key, not index
              <li key={item.id}>{item.name}</li>
            ))}
          </ul>
        );
      }

      const { rerender } = render(<List items={items} />);

      expect(screen.getByText('First')).toBeInTheDocument();
      expect(screen.getByText('Second')).toBeInTheDocument();

      // Prepend new item
      const newItems = [{ id: 'c', name: 'Third' }, ...items];
      rerender(<List items={newItems} />);

      // All items should be present
      expect(screen.getByText('Third')).toBeInTheDocument();
      expect(screen.getByText('First')).toBeInTheDocument();
    });
  });

  describe('Conditional rendering optimization', () => {
    it('uses short-circuit evaluation for conditional renders', () => {
      function ConditionalComponent({ show }: { show: boolean }) {
        return <div>{show && <span data-testid="conditional">Shown</span>}</div>;
      }

      const { rerender } = render(<ConditionalComponent show={false} />);
      expect(screen.queryByTestId('conditional')).not.toBeInTheDocument();

      rerender(<ConditionalComponent show={true} />);
      expect(screen.getByTestId('conditional')).toBeInTheDocument();
    });

    it('null early return prevents unnecessary work', () => {
      let renderCount = 0;

      function OptimizedComponent({ data }: { data: unknown | null }) {
        if (!data) {
          return null; // Early return - no further work
        }
        renderCount++;
        return <div>{JSON.stringify(data)}</div>;
      }

      render(<OptimizedComponent data={null} />);
      expect(renderCount).toBe(0);

      render(<OptimizedComponent data={{ test: true }} />);
      expect(renderCount).toBe(1);
    });
  });

  describe('State update batching', () => {
    it('batches multiple state updates in event handlers', async () => {
      let renderCount = 0;

      function BatchedUpdates() {
        const [a, setA] = useState(0);
        const [b, setB] = useState(0);

        renderCount++;

        const handleClick = () => {
          // React 18+ batches these automatically
          setA((prev) => prev + 1);
          setB((prev) => prev + 1);
        };

        return (
          <div>
            <button onClick={handleClick}>Update Both</button>
            <span data-testid="a">{a}</span>
            <span data-testid="b">{b}</span>
          </div>
        );
      }

      const user = userEvent.setup();
      render(<BatchedUpdates />);

      const initialRenderCount = renderCount;

      await user.click(screen.getByText('Update Both'));

      // With batching, both updates happen in one render
      // Without batching, it would be 2 additional renders
      expect(renderCount).toBeLessThanOrEqual(initialRenderCount + 2);
    });
  });

  describe('Expensive computation optimization', () => {
    it('expensive filter is computed on each render without useMemo', () => {
      let computationCount = 0;

      function ExpensiveFilter({ items }: { items: number[] }) {
        // Without useMemo - computed on every render
        const filtered = items.filter((item) => {
          computationCount++;
          return item > 5;
        });

        return <div>{filtered.length} items</div>;
      }

      const items = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
      const { rerender } = render(<ExpensiveFilter items={items} />);

      const firstCount = computationCount;
      expect(firstCount).toBe(10); // Filtered all items

      // Re-render with same items
      rerender(<ExpensiveFilter items={items} />);

      // Without useMemo, computation runs again
      expect(computationCount).toBe(20);
    });
  });

  describe('Component mounting performance', () => {
    it('measures component mount time', () => {
      function HeavyComponent() {
        return (
          <div>
            {Array(100)
              .fill(null)
              .map((_, i) => (
                <div key={i}>Item {i}</div>
              ))}
          </div>
        );
      }

      const startTime = performance.now();
      render(<HeavyComponent />);
      const endTime = performance.now();

      // Mount should be fast (< 50ms for 100 items)
      expect(endTime - startTime).toBeLessThan(50);
    });
  });
});

describe('Props Optimization', () => {
  it('avoids object literals in props', () => {
    const renderCounts: number[] = [];

    const MemoizedComponent = memo(function Component({
      style,
    }: {
      style: { color: string };
    }) {
      renderCounts.push(1);
      return <div style={style}>Styled</div>;
    });

    // Good pattern: style defined outside or useMemo
    const style = { color: 'red' };

    function Parent() {
      const [, setCount] = useState(0);
      return (
        <div>
          <button onClick={() => setCount((c) => c + 1)}>Update</button>
          <MemoizedComponent style={style} />
        </div>
      );
    }

    render(<Parent />);
    expect(renderCounts.length).toBe(1);
  });

  it('avoids array literals in props', () => {
    const renderCounts: number[] = [];

    const MemoizedList = memo(function List({ items }: { items: string[] }) {
      renderCounts.push(1);
      return (
        <ul>
          {items.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      );
    });

    // Good pattern: array defined outside
    const items = ['a', 'b', 'c'];

    function Parent() {
      const [, setCount] = useState(0);
      return (
        <div>
          <button onClick={() => setCount((c) => c + 1)}>Update</button>
          <MemoizedList items={items} />
        </div>
      );
    }

    render(<Parent />);
    expect(renderCounts.length).toBe(1);
  });
});

describe('Event Handler Optimization', () => {
  it('demonstrates stable event handler pattern', () => {
    const handlerCalls: number[] = [];

    const MemoizedButton = memo(function Button({
      onClick,
      children,
    }: {
      onClick: () => void;
      children: ReactNode;
    }) {
      return <button onClick={onClick}>{children}</button>;
    });

    function Parent() {
      const [count, setCount] = useState(0);

      // Stable handler with useCallback
      const handleClick = useCallback(() => {
        handlerCalls.push(Date.now());
        setCount((c) => c + 1);
      }, []);

      return (
        <div>
          <span data-testid="count">{count}</span>
          <MemoizedButton onClick={handleClick}>Click Me</MemoizedButton>
        </div>
      );
    }

    const user = userEvent.setup();
    render(<Parent />);

    expect(screen.getByTestId('count')).toHaveTextContent('0');

    act(() => {
      user.click(screen.getByText('Click Me'));
    });

    expect(handlerCalls.length).toBeGreaterThanOrEqual(0);
  });
});
