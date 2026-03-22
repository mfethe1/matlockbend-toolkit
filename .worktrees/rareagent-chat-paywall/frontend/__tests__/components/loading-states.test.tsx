import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Suspense } from 'react';

// Mock loading component
function LoadingSpinner() {
  return <div data-testid="loading-spinner" role="status" aria-label="Loading">Loading...</div>;
}

// Mock async component that uses React Query
function AsyncDataDisplay({
  isLoading,
  isError,
  data,
  error,
}: {
  isLoading: boolean;
  isError: boolean;
  data: string | null;
  error: Error | null;
}) {
  if (isLoading) {
    return <LoadingSpinner />;
  }

  if (isError) {
    return <div data-testid="error-state" role="alert">{error?.message || 'An error occurred'}</div>;
  }

  if (!data) {
    return <div data-testid="empty-state">No data available</div>;
  }

  return <div data-testid="data-display">{data}</div>;
}

describe('Loading States', () => {
  describe('LoadingSpinner', () => {
    it('renders loading indicator', () => {
      render(<LoadingSpinner />);

      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
      expect(screen.getByRole('status')).toBeInTheDocument();
    });

    it('has accessible label', () => {
      render(<LoadingSpinner />);

      expect(screen.getByLabelText(/loading/i)).toBeInTheDocument();
    });
  });

  describe('AsyncDataDisplay', () => {
    it('shows loading state', () => {
      render(
        <AsyncDataDisplay
          isLoading={true}
          isError={false}
          data={null}
          error={null}
        />
      );

      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
    });

    it('shows error state', () => {
      render(
        <AsyncDataDisplay
          isLoading={false}
          isError={true}
          data={null}
          error={new Error('Failed to fetch')}
        />
      );

      expect(screen.getByTestId('error-state')).toBeInTheDocument();
      expect(screen.getByText(/failed to fetch/i)).toBeInTheDocument();
    });

    it('shows error state with fallback message', () => {
      render(
        <AsyncDataDisplay
          isLoading={false}
          isError={true}
          data={null}
          error={null}
        />
      );

      expect(screen.getByText(/an error occurred/i)).toBeInTheDocument();
    });

    it('shows empty state', () => {
      render(
        <AsyncDataDisplay
          isLoading={false}
          isError={false}
          data={null}
          error={null}
        />
      );

      expect(screen.getByTestId('empty-state')).toBeInTheDocument();
    });

    it('shows data state', () => {
      render(
        <AsyncDataDisplay
          isLoading={false}
          isError={false}
          data="Test Data"
          error={null}
        />
      );

      expect(screen.getByTestId('data-display')).toBeInTheDocument();
      expect(screen.getByText('Test Data')).toBeInTheDocument();
    });
  });

  describe('State Transitions', () => {
    it('transitions from loading to data', () => {
      const { rerender } = render(
        <AsyncDataDisplay
          isLoading={true}
          isError={false}
          data={null}
          error={null}
        />
      );

      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();

      rerender(
        <AsyncDataDisplay
          isLoading={false}
          isError={false}
          data="Loaded Data"
          error={null}
        />
      );

      expect(screen.queryByTestId('loading-spinner')).not.toBeInTheDocument();
      expect(screen.getByTestId('data-display')).toBeInTheDocument();
    });

    it('transitions from loading to error', () => {
      const { rerender } = render(
        <AsyncDataDisplay
          isLoading={true}
          isError={false}
          data={null}
          error={null}
        />
      );

      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();

      rerender(
        <AsyncDataDisplay
          isLoading={false}
          isError={true}
          data={null}
          error={new Error('Network error')}
        />
      );

      expect(screen.queryByTestId('loading-spinner')).not.toBeInTheDocument();
      expect(screen.getByTestId('error-state')).toBeInTheDocument();
    });

    it('transitions from error to data after retry', () => {
      const { rerender } = render(
        <AsyncDataDisplay
          isLoading={false}
          isError={true}
          data={null}
          error={new Error('Failed')}
        />
      );

      expect(screen.getByTestId('error-state')).toBeInTheDocument();

      // Simulate retry with loading
      rerender(
        <AsyncDataDisplay
          isLoading={true}
          isError={false}
          data={null}
          error={null}
        />
      );

      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();

      // Retry succeeds
      rerender(
        <AsyncDataDisplay
          isLoading={false}
          isError={false}
          data="Retry Succeeded"
          error={null}
        />
      );

      expect(screen.getByTestId('data-display')).toBeInTheDocument();
    });
  });
});

describe('Suspense Loading States', () => {
  it('shows fallback during suspense', async () => {
    let resolve: (value: string) => void;
    const promise = new Promise<string>((r) => { resolve = r; });

    function SuspenseChild() {
      throw promise;
    }

    render(
      <Suspense fallback={<div data-testid="suspense-fallback">Loading...</div>}>
        <SuspenseChild />
      </Suspense>
    );

    expect(screen.getByTestId('suspense-fallback')).toBeInTheDocument();
  });
});

describe('React Query Loading States', () => {
  const createWrapper = () => {
    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    });
    return ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
  };

  it('shows loading during initial fetch', async () => {
    // Simulate initial loading state
    const MockQueryComponent = () => {
      const mockQueryResult = {
        isLoading: true,
        isFetching: true,
        isError: false,
        data: undefined,
        error: null,
      };

      if (mockQueryResult.isLoading) {
        return <LoadingSpinner />;
      }
      return <div>Data loaded</div>;
    };

    render(<MockQueryComponent />, { wrapper: createWrapper() });

    expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
  });

  it('distinguishes between loading and background fetching', () => {
    const MockFetchingComponent = ({
      isLoading,
      isFetching,
      data,
    }: {
      isLoading: boolean;
      isFetching: boolean;
      data: string | null;
    }) => {
      if (isLoading) {
        return <div data-testid="full-loading">Full loading...</div>;
      }

      return (
        <div>
          <div data-testid="data">{data}</div>
          {isFetching && <div data-testid="background-fetching">Updating...</div>}
        </div>
      );
    };

    // Initial load
    const { rerender } = render(
      <MockFetchingComponent isLoading={true} isFetching={true} data={null} />
    );
    expect(screen.getByTestId('full-loading')).toBeInTheDocument();

    // Data loaded
    rerender(
      <MockFetchingComponent isLoading={false} isFetching={false} data="Hello" />
    );
    expect(screen.getByTestId('data')).toBeInTheDocument();
    expect(screen.queryByTestId('background-fetching')).not.toBeInTheDocument();

    // Background refetch
    rerender(
      <MockFetchingComponent isLoading={false} isFetching={true} data="Hello" />
    );
    expect(screen.getByTestId('data')).toBeInTheDocument();
    expect(screen.getByTestId('background-fetching')).toBeInTheDocument();
  });
});

describe('Skeleton Loading States', () => {
  function SkeletonCard() {
    return (
      <div data-testid="skeleton-card" className="animate-pulse">
        <div className="h-4 bg-gray-200 rounded w-3/4 mb-2" />
        <div className="h-4 bg-gray-200 rounded w-1/2" />
      </div>
    );
  }

  function DataCard({ title, description }: { title: string; description: string }) {
    return (
      <div data-testid="data-card">
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
    );
  }

  function ContentLoader({ isLoading, data }: { isLoading: boolean; data: { title: string; description: string } | null }) {
    if (isLoading) {
      return (
        <div data-testid="skeleton-list">
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
        </div>
      );
    }

    if (!data) {
      return <div data-testid="no-content">No content available</div>;
    }

    return <DataCard title={data.title} description={data.description} />;
  }

  it('renders skeleton loading state', () => {
    render(<ContentLoader isLoading={true} data={null} />);

    const skeletons = screen.getAllByTestId('skeleton-card');
    expect(skeletons).toHaveLength(3);
  });

  it('transitions from skeleton to content', () => {
    const { rerender } = render(<ContentLoader isLoading={true} data={null} />);

    expect(screen.getByTestId('skeleton-list')).toBeInTheDocument();

    rerender(
      <ContentLoader
        isLoading={false}
        data={{ title: 'Test', description: 'Description' }}
      />
    );

    expect(screen.queryByTestId('skeleton-list')).not.toBeInTheDocument();
    expect(screen.getByTestId('data-card')).toBeInTheDocument();
  });

  it('shows empty state when no data after loading', () => {
    const { rerender } = render(<ContentLoader isLoading={true} data={null} />);

    expect(screen.getByTestId('skeleton-list')).toBeInTheDocument();

    rerender(<ContentLoader isLoading={false} data={null} />);

    expect(screen.getByTestId('no-content')).toBeInTheDocument();
  });
});

describe('Button Loading States', () => {
  function LoadingButton({
    isLoading,
    onClick,
    children,
  }: {
    isLoading: boolean;
    onClick: () => void;
    children: React.ReactNode;
  }) {
    return (
      <button
        onClick={onClick}
        disabled={isLoading}
        aria-busy={isLoading}
        data-testid="loading-button"
      >
        {isLoading ? (
          <>
            <span className="animate-spin">⏳</span>
            <span className="sr-only">Loading</span>
          </>
        ) : (
          children
        )}
      </button>
    );
  }

  it('renders normal state', () => {
    const onClick = jest.fn();
    render(
      <LoadingButton isLoading={false} onClick={onClick}>
        Submit
      </LoadingButton>
    );

    expect(screen.getByText('Submit')).toBeInTheDocument();
    expect(screen.getByTestId('loading-button')).not.toBeDisabled();
  });

  it('renders loading state', () => {
    const onClick = jest.fn();
    render(
      <LoadingButton isLoading={true} onClick={onClick}>
        Submit
      </LoadingButton>
    );

    expect(screen.queryByText('Submit')).not.toBeInTheDocument();
    expect(screen.getByTestId('loading-button')).toBeDisabled();
    expect(screen.getByTestId('loading-button')).toHaveAttribute('aria-busy', 'true');
  });

  it('shows loading text for screen readers', () => {
    const onClick = jest.fn();
    render(
      <LoadingButton isLoading={true} onClick={onClick}>
        Submit
      </LoadingButton>
    );

    expect(screen.getByText('Loading')).toBeInTheDocument();
  });
});
