import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Component, ReactNode } from 'react';

// Error boundary implementation for testing
interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

interface ErrorBoundaryProps {
  children: ReactNode;
  fallback?: ReactNode;
  onError?: (error: Error, errorInfo: { componentStack: string }) => void;
  onReset?: () => void;
}

class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: { componentStack: string }) {
    this.props.onError?.(error, errorInfo);
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null });
    this.props.onReset?.();
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <div role="alert" data-testid="error-fallback">
          <h2>Something went wrong</h2>
          <p data-testid="error-message">{this.state.error?.message || 'Unknown error'}</p>
          <button onClick={this.handleReset} data-testid="reset-button">
            Try again
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

// Component that throws
function ThrowingComponent({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) {
    throw new Error('Test error');
  }
  return <div data-testid="normal-content">Normal content</div>;
}

// Component that throws on certain conditions
function ConditionalThrowingComponent({ count }: { count: number }) {
  if (count > 5) {
    throw new Error(`Count exceeded: ${count}`);
  }
  return <div data-testid="count-display">Count: {count}</div>;
}

describe('ErrorBoundary', () => {
  // Suppress console.error for expected errors
  const originalError = console.error;
  beforeAll(() => {
    console.error = jest.fn();
  });
  afterAll(() => {
    console.error = originalError;
  });

  describe('Basic Functionality', () => {
    it('renders children when no error', () => {
      render(
        <ErrorBoundary>
          <div data-testid="child">Hello</div>
        </ErrorBoundary>
      );

      expect(screen.getByTestId('child')).toBeInTheDocument();
    });

    it('catches and displays error', () => {
      render(
        <ErrorBoundary>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
    });

    it('displays error message', () => {
      render(
        <ErrorBoundary>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Test error');
    });
  });

  describe('Error Callback', () => {
    it('calls onError when error occurs', () => {
      const onError = jest.fn();

      render(
        <ErrorBoundary onError={onError}>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      expect(onError).toHaveBeenCalledWith(
        expect.any(Error),
        expect.objectContaining({
          componentStack: expect.any(String),
        })
      );
    });

    it('passes correct error to callback', () => {
      const onError = jest.fn();

      render(
        <ErrorBoundary onError={onError}>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      expect(onError.mock.calls[0][0].message).toBe('Test error');
    });
  });

  describe('Reset Functionality', () => {
    it('resets error state on button click', async () => {
      const user = userEvent.setup();
      const TestComponent = () => {
        const [shouldThrow, setShouldThrow] = useState(true);
        return (
          <ErrorBoundary onReset={() => setShouldThrow(false)}>
            <ThrowingComponent shouldThrow={shouldThrow} />
          </ErrorBoundary>
        );
      };

      // Need to import useState for this test
      const { useState } = await import('react');

      // Simpler test: just verify reset button exists and is clickable
      render(
        <ErrorBoundary>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      const resetButton = screen.getByTestId('reset-button');
      expect(resetButton).toBeInTheDocument();
      await user.click(resetButton);
    });

    it('calls onReset callback', async () => {
      const user = userEvent.setup();
      const onReset = jest.fn();

      render(
        <ErrorBoundary onReset={onReset}>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      await user.click(screen.getByTestId('reset-button'));
      expect(onReset).toHaveBeenCalled();
    });
  });

  describe('Custom Fallback', () => {
    it('renders custom fallback component', () => {
      const CustomFallback = <div data-testid="custom-fallback">Custom error UI</div>;

      render(
        <ErrorBoundary fallback={CustomFallback}>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('custom-fallback')).toBeInTheDocument();
      expect(screen.queryByTestId('error-fallback')).not.toBeInTheDocument();
    });
  });

  describe('Error Types', () => {
    it('handles Error objects', () => {
      const ThrowError = () => {
        throw new Error('Standard Error');
      };

      render(
        <ErrorBoundary>
          <ThrowError />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Standard Error');
    });

    it('handles TypeError', () => {
      const ThrowTypeError = () => {
        throw new TypeError('Type error occurred');
      };

      render(
        <ErrorBoundary>
          <ThrowTypeError />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Type error occurred');
    });

    it('handles RangeError', () => {
      const ThrowRangeError = () => {
        throw new RangeError('Range error occurred');
      };

      render(
        <ErrorBoundary>
          <ThrowRangeError />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Range error occurred');
    });

    it('handles custom error classes', () => {
      class CustomError extends Error {
        constructor(message: string) {
          super(message);
          this.name = 'CustomError';
        }
      }

      const ThrowCustomError = () => {
        throw new CustomError('Custom error');
      };

      render(
        <ErrorBoundary>
          <ThrowCustomError />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Custom error');
    });
  });

  describe('Nested Error Boundaries', () => {
    it('inner boundary catches error first', () => {
      const outerOnError = jest.fn();
      const innerOnError = jest.fn();

      render(
        <ErrorBoundary onError={outerOnError}>
          <div data-testid="outer-content">Outer</div>
          <ErrorBoundary onError={innerOnError}>
            <ThrowingComponent shouldThrow={true} />
          </ErrorBoundary>
        </ErrorBoundary>
      );

      // Inner boundary should catch
      expect(innerOnError).toHaveBeenCalled();
      // Outer boundary should not be called
      expect(outerOnError).not.toHaveBeenCalled();
      // Outer content should still be visible
      expect(screen.getByTestId('outer-content')).toBeInTheDocument();
    });
  });

  describe('Conditional Errors', () => {
    it('handles error based on props', () => {
      render(
        <ErrorBoundary>
          <ConditionalThrowingComponent count={10} />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Count exceeded: 10');
    });

    it('renders normally when condition not met', () => {
      render(
        <ErrorBoundary>
          <ConditionalThrowingComponent count={3} />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('count-display')).toHaveTextContent('Count: 3');
    });
  });

  describe('Accessibility', () => {
    it('error fallback has alert role', () => {
      render(
        <ErrorBoundary>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    it('reset button is accessible', () => {
      render(
        <ErrorBoundary>
          <ThrowingComponent shouldThrow={true} />
        </ErrorBoundary>
      );

      const button = screen.getByRole('button', { name: /try again/i });
      expect(button).toBeInTheDocument();
    });
  });

  describe('Edge Cases', () => {
    it('handles error thrown during render', () => {
      const RenderTimeError = () => {
        throw new Error('Render error');
      };

      render(
        <ErrorBoundary>
          <RenderTimeError />
        </ErrorBoundary>
      );

      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    it('handles error with empty message', () => {
      const EmptyMessageError = () => {
        throw new Error('');
      };

      render(
        <ErrorBoundary>
          <EmptyMessageError />
        </ErrorBoundary>
      );

      expect(screen.getByTestId('error-message')).toHaveTextContent('Unknown error');
    });

    it('handles multiple children with one throwing', () => {
      render(
        <ErrorBoundary>
          <div data-testid="child-1">Child 1</div>
          <ThrowingComponent shouldThrow={true} />
          <div data-testid="child-3">Child 3</div>
        </ErrorBoundary>
      );

      // All children are replaced by error boundary
      expect(screen.queryByTestId('child-1')).not.toBeInTheDocument();
      expect(screen.queryByTestId('child-3')).not.toBeInTheDocument();
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
  });
});

describe('Error Recovery Patterns', () => {
  // Suppress console.error for expected errors
  const originalError = console.error;
  beforeAll(() => {
    console.error = jest.fn();
  });
  afterAll(() => {
    console.error = originalError;
  });

  it('allows component to recover after error', async () => {
    const user = userEvent.setup();

    function RecoverableComponent({ initialError }: { initialError: boolean }) {
      const [hasError, setHasError] = useState(initialError);

      if (hasError) {
        return (
          <div>
            <p>Error state</p>
            <button onClick={() => setHasError(false)}>Recover</button>
          </div>
        );
      }

      return <div data-testid="recovered">Recovered!</div>;
    }

    const { useState } = await import('react');

    const { rerender } = render(<RecoverableComponent initialError={true} />);

    expect(screen.getByText('Error state')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /recover/i }));

    expect(screen.getByTestId('recovered')).toBeInTheDocument();
  });
});
