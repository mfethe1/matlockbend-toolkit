import { render, screen, fireEvent } from '@testing-library/react';
import {
  ErrorBoundary,
  ErrorFallback,
  PageErrorFallback,
  InlineError,
} from '@/components/ui/error-boundary';

// Component that throws an error
function ThrowError({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) {
    throw new Error('Test error');
  }
  return <div>Content rendered successfully</div>;
}

// Suppress console.error for these tests since errors are expected
const originalError = console.error;
beforeAll(() => {
  console.error = jest.fn();
});
afterAll(() => {
  console.error = originalError;
});

describe('ErrorBoundary', () => {
  it('renders children when no error', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={false} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Content rendered successfully')).toBeInTheDocument();
  });

  it('renders fallback UI when error occurs', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
  });

  it('renders custom fallback when provided', () => {
    render(
      <ErrorBoundary fallback={<div>Custom error message</div>}>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Custom error message')).toBeInTheDocument();
  });

  it('calls onError callback when error occurs', () => {
    const handleError = jest.fn();
    render(
      <ErrorBoundary onError={handleError}>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(handleError).toHaveBeenCalledTimes(1);
    expect(handleError.mock.calls[0][0].message).toBe('Test error');
  });

  it('displays custom message when provided', () => {
    render(
      <ErrorBoundary message="Custom error description">
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Custom error description')).toBeInTheDocument();
  });

  it('allows retry after error', () => {
    const { rerender } = render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Something went wrong')).toBeInTheDocument();

    // Click retry
    const retryButton = screen.getByRole('button', { name: /try again/i });
    fireEvent.click(retryButton);

    // Re-render with non-throwing component
    rerender(
      <ErrorBoundary>
        <ThrowError shouldThrow={false} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Content rendered successfully')).toBeInTheDocument();
  });
});

describe('ErrorFallback', () => {
  it('renders default message', () => {
    render(<ErrorFallback />);

    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
    expect(screen.getByText('An unexpected error occurred. Please try again.')).toBeInTheDocument();
  });

  it('renders custom message', () => {
    render(<ErrorFallback message="Custom message" />);

    expect(screen.getByText('Custom message')).toBeInTheDocument();
  });

  it('renders retry button when onRetry provided', () => {
    const handleRetry = jest.fn();
    render(<ErrorFallback onRetry={handleRetry} />);

    const retryButton = screen.getByRole('button', { name: /try again/i });
    fireEvent.click(retryButton);

    expect(handleRetry).toHaveBeenCalledTimes(1);
  });

  it('does not render retry button when onRetry not provided', () => {
    render(<ErrorFallback />);

    expect(screen.queryByRole('button', { name: /try again/i })).not.toBeInTheDocument();
  });
});

describe('PageErrorFallback', () => {
  it('renders error with reset button', () => {
    const error = new Error('Page error');
    const handleReset = jest.fn();

    render(<PageErrorFallback error={error} reset={handleReset} />);

    expect(screen.getByText('Something went wrong')).toBeInTheDocument();

    const resetButton = screen.getByRole('button', { name: /try again/i });
    fireEvent.click(resetButton);

    expect(handleReset).toHaveBeenCalledTimes(1);
  });

  it('renders go home button', () => {
    const error = new Error('Page error');
    const handleReset = jest.fn();

    render(<PageErrorFallback error={error} reset={handleReset} />);

    expect(screen.getByRole('button', { name: /go home/i })).toBeInTheDocument();
  });
});

describe('InlineError', () => {
  it('renders error message with icon', () => {
    render(<InlineError message="Field is required" />);

    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(screen.getByText('Field is required')).toBeInTheDocument();
  });

  it('applies custom className', () => {
    render(<InlineError message="Error" className="mt-2" />);

    const alert = screen.getByRole('alert');
    expect(alert.className).toContain('mt-2');
  });
});
