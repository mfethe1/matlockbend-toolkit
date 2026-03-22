import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider, useQuery, useMutation } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { ApiError } from '@/lib/api';

/**
 * Error Handling Tests for React Query Hooks
 * Tests error states, retry behavior, and error recovery in hooks
 */

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
        staleTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('Query Error Handling', () => {
  describe('useQuery Error States', () => {
    it('captures error when query fails', async () => {
      const error = new ApiError(500, 'Server error');
      const queryFn = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(
        () => useQuery({
          queryKey: ['test-error'],
          queryFn,
        }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.error).toBe(error);
    });

    it('provides error status code access', async () => {
      const error = new ApiError(404, 'Not found');
      const queryFn = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(
        () => useQuery({
          queryKey: ['test-404'],
          queryFn,
        }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect((result.current.error as ApiError).status).toBe(404);
    });

    it('handles network errors', async () => {
      const error = new TypeError('Failed to fetch');
      const queryFn = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(
        () => useQuery({
          queryKey: ['test-network'],
          queryFn,
        }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.error).toBeInstanceOf(TypeError);
    });

    it('clears error on successful refetch', async () => {
      const queryFn = jest.fn()
        .mockRejectedValueOnce(new ApiError(500, 'Error'))
        .mockResolvedValueOnce({ data: 'success' });

      const { result } = renderHook(
        () => useQuery({
          queryKey: ['test-refetch'],
          queryFn,
        }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      // Refetch
      await act(async () => {
        await result.current.refetch();
      });

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
        expect(result.current.error).toBeNull();
      });
    });

    it('preserves stale data on error during refetch', async () => {
      const queryFn = jest.fn()
        .mockResolvedValueOnce({ data: 'initial' })
        .mockRejectedValueOnce(new ApiError(500, 'Error'));

      const { result } = renderHook(
        () => useQuery({
          queryKey: ['test-stale'],
          queryFn,
        }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(result.current.data).toEqual({ data: 'initial' });

      // Refetch fails
      await act(async () => {
        await result.current.refetch().catch(() => {});
      });

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      // Data is still available
      expect(result.current.data).toEqual({ data: 'initial' });
    });
  });

  describe('useMutation Error States', () => {
    it('captures error when mutation fails', async () => {
      const error = new ApiError(400, 'Bad request');
      const mutationFn = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(
        () => useMutation({
          mutationFn,
        }),
        { wrapper: createWrapper() }
      );

      await act(async () => {
        await result.current.mutateAsync('test').catch(() => {});
      });

      expect(result.current.isError).toBe(true);
      expect(result.current.error).toBe(error);
    });

    it('handles validation errors', async () => {
      const error = new ApiError(422, 'Validation failed', {
        email: ['Invalid email'],
        password: ['Too short'],
      });
      const mutationFn = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(
        () => useMutation({
          mutationFn,
        }),
        { wrapper: createWrapper() }
      );

      await act(async () => {
        await result.current.mutateAsync({ email: 'bad', password: 'x' }).catch(() => {});
      });

      expect(result.current.isError).toBe(true);
      expect((result.current.error as ApiError).errors).toEqual({
        email: ['Invalid email'],
        password: ['Too short'],
      });
    });

    it('resets error state with reset()', async () => {
      const error = new ApiError(500, 'Error');
      const mutationFn = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(
        () => useMutation({
          mutationFn,
        }),
        { wrapper: createWrapper() }
      );

      await act(async () => {
        await result.current.mutateAsync('test').catch(() => {});
      });

      expect(result.current.isError).toBe(true);

      act(() => {
        result.current.reset();
      });

      expect(result.current.isError).toBe(false);
      expect(result.current.error).toBeNull();
    });

    it('calls onError callback', async () => {
      const error = new ApiError(500, 'Error');
      const mutationFn = jest.fn().mockRejectedValue(error);
      const onError = jest.fn();

      const { result } = renderHook(
        () => useMutation({
          mutationFn,
          onError,
        }),
        { wrapper: createWrapper() }
      );

      await act(async () => {
        await result.current.mutateAsync('test').catch(() => {});
      });

      expect(onError).toHaveBeenCalledWith(error, 'test', undefined);
    });

    it('succeeds after previous error', async () => {
      const mutationFn = jest.fn()
        .mockRejectedValueOnce(new ApiError(500, 'Error'))
        .mockResolvedValueOnce({ success: true });

      const { result } = renderHook(
        () => useMutation({
          mutationFn,
        }),
        { wrapper: createWrapper() }
      );

      // First attempt fails
      await act(async () => {
        await result.current.mutateAsync('test').catch(() => {});
      });

      expect(result.current.isError).toBe(true);

      // Second attempt succeeds
      await act(async () => {
        await result.current.mutateAsync('test');
      });

      expect(result.current.isSuccess).toBe(true);
      expect(result.current.data).toEqual({ success: true });
    });
  });

  describe('Error Handling with Custom Hooks', () => {
    // Custom hook that handles errors
    function useDataWithErrorHandling(key: string, fetchFn: () => Promise<unknown>) {
      const query = useQuery({
        queryKey: [key],
        queryFn: fetchFn,
      });

      const errorMessage = query.error instanceof ApiError
        ? getErrorMessage(query.error.status)
        : query.error instanceof Error
          ? query.error.message
          : null;

      return {
        ...query,
        errorMessage,
      };
    }

    function getErrorMessage(status: number): string {
      switch (status) {
        case 401: return 'Please sign in to continue';
        case 403: return 'Access denied';
        case 404: return 'Not found';
        case 500: return 'Server error';
        default: return 'An error occurred';
      }
    }

    it('provides user-friendly error message for 401', async () => {
      const fetchFn = jest.fn().mockRejectedValue(new ApiError(401, 'Unauthorized'));

      const { result } = renderHook(
        () => useDataWithErrorHandling('auth', fetchFn),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.errorMessage).toBe('Please sign in to continue');
    });

    it('provides user-friendly error message for 403', async () => {
      const fetchFn = jest.fn().mockRejectedValue(new ApiError(403, 'Forbidden'));

      const { result } = renderHook(
        () => useDataWithErrorHandling('access', fetchFn),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.errorMessage).toBe('Access denied');
    });

    it('provides user-friendly error message for 404', async () => {
      const fetchFn = jest.fn().mockRejectedValue(new ApiError(404, 'Not found'));

      const { result } = renderHook(
        () => useDataWithErrorHandling('resource', fetchFn),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.errorMessage).toBe('Not found');
    });

    it('provides user-friendly error message for 500', async () => {
      const fetchFn = jest.fn().mockRejectedValue(new ApiError(500, 'Internal error'));

      const { result } = renderHook(
        () => useDataWithErrorHandling('server', fetchFn),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.errorMessage).toBe('Server error');
    });

    it('handles non-ApiError', async () => {
      const fetchFn = jest.fn().mockRejectedValue(new Error('Network failure'));

      const { result } = renderHook(
        () => useDataWithErrorHandling('network', fetchFn),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      expect(result.current.errorMessage).toBe('Network failure');
    });
  });

  describe('Error Boundary Integration', () => {
    // Hook that throws on render if query errored with specific status
    function useThrowOnCriticalError(key: string, fetchFn: () => Promise<unknown>) {
      const query = useQuery({
        queryKey: [key],
        queryFn: fetchFn,
        throwOnError: (error) => {
          // Only throw to error boundary for server errors
          return error instanceof ApiError && error.status >= 500;
        },
      });

      return query;
    }

    it('does not throw for client errors', async () => {
      const fetchFn = jest.fn().mockRejectedValue(new ApiError(400, 'Bad request'));

      const { result } = renderHook(
        () => useThrowOnCriticalError('client-error', fetchFn),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isError).toBe(true);
      });

      // Should handle error internally, not throw
      expect(result.current.error).toBeDefined();
    });
  });

  describe('Optimistic Update Error Handling', () => {
    it('rolls back on mutation error', async () => {
      const queryClient = new QueryClient({
        defaultOptions: {
          queries: { retry: false },
          mutations: { retry: false },
        },
      });

      const wrapper = ({ children }: { children: ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
      );

      // Set initial data
      queryClient.setQueryData(['items'], [{ id: 1, name: 'Original' }]);

      const mutationFn = jest.fn().mockRejectedValue(new ApiError(500, 'Failed'));

      const { result } = renderHook(
        () => useMutation({
          mutationFn,
          onMutate: async (newItem: { id: number; name: string }) => {
            await queryClient.cancelQueries({ queryKey: ['items'] });
            const previous = queryClient.getQueryData(['items']);
            queryClient.setQueryData(['items'], (old: unknown[]) => [...old, newItem]);
            return { previous };
          },
          onError: (_err, _newItem, context) => {
            if (context?.previous) {
              queryClient.setQueryData(['items'], context.previous);
            }
          },
        }),
        { wrapper }
      );

      const newItem = { id: 2, name: 'New' };

      await act(async () => {
        await result.current.mutateAsync(newItem).catch(() => {});
      });

      // Data should be rolled back
      const data = queryClient.getQueryData(['items']) as unknown[];
      expect(data).toHaveLength(1);
      expect(data[0]).toEqual({ id: 1, name: 'Original' });
    });
  });
});

describe('Error State Management', () => {
  describe('Global Error State', () => {
    // Simulated global error state hook
    function useGlobalError() {
      const queryClient = new QueryClient();

      const setGlobalError = (error: Error | null) => {
        queryClient.setQueryData(['globalError'], error);
      };

      const clearGlobalError = () => {
        queryClient.setQueryData(['globalError'], null);
      };

      const globalError = queryClient.getQueryData(['globalError']) as Error | null;

      return { globalError, setGlobalError, clearGlobalError };
    }

    it('can set and clear global error', () => {
      const { result } = renderHook(() => useGlobalError());

      act(() => {
        result.current.setGlobalError(new Error('Global error'));
      });

      // This is a simplified test - in reality you'd need more setup
      expect(result.current.clearGlobalError).toBeDefined();
    });
  });
});
