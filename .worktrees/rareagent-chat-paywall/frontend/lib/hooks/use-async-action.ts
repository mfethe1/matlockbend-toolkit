'use client';

import { useState, useCallback } from 'react';
import { toast } from '@/components/ui/use-toast';
import { getErrorMessage } from '@/lib/utils';

/**
 * Async action state
 */
interface AsyncActionState<T> {
  data: T | null;
  error: Error | null;
  isLoading: boolean;
  isSuccess: boolean;
  isError: boolean;
}

/**
 * Options for async action hook
 */
interface UseAsyncActionOptions<T> {
  /** Success message to show in toast */
  successMessage?: string;
  /** Error message to show in toast (overrides error.message) */
  errorMessage?: string;
  /** Callback on success */
  onSuccess?: (data: T) => void;
  /** Callback on error */
  onError?: (error: Error) => void;
  /** Show toast notifications */
  showToast?: boolean;
}

/**
 * Hook for handling async actions with loading, error, and success states
 *
 * @example
 * const { execute, isLoading, isError, error } = useAsyncAction(async () => {
 *   const response = await api.createTicket(data);
 *   return response;
 * }, {
 *   successMessage: 'Ticket created successfully',
 *   onSuccess: (data) => router.push(`/tickets/${data.id}`),
 * });
 *
 * // In form submit handler:
 * const handleSubmit = async (e) => {
 *   e.preventDefault();
 *   await execute();
 * };
 */
export function useAsyncAction<T>(
  action: () => Promise<T>,
  options: UseAsyncActionOptions<T> = {}
) {
  const {
    successMessage,
    errorMessage,
    onSuccess,
    onError,
    showToast = true,
  } = options;

  const [state, setState] = useState<AsyncActionState<T>>({
    data: null,
    error: null,
    isLoading: false,
    isSuccess: false,
    isError: false,
  });

  const execute = useCallback(async (): Promise<T | null> => {
    setState({
      data: null,
      error: null,
      isLoading: true,
      isSuccess: false,
      isError: false,
    });

    try {
      const result = await action();

      setState({
        data: result,
        error: null,
        isLoading: false,
        isSuccess: true,
        isError: false,
      });

      if (showToast && successMessage) {
        toast.success(successMessage);
      }

      onSuccess?.(result);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error(String(err));

      setState({
        data: null,
        error,
        isLoading: false,
        isSuccess: false,
        isError: true,
      });

      if (showToast) {
        toast.error(
          errorMessage || 'An error occurred',
          getErrorMessage(error)
        );
      }

      onError?.(error);
      return null;
    }
  }, [action, successMessage, errorMessage, onSuccess, onError, showToast]);

  const reset = useCallback(() => {
    setState({
      data: null,
      error: null,
      isLoading: false,
      isSuccess: false,
      isError: false,
    });
  }, []);

  return {
    ...state,
    execute,
    reset,
  };
}

/**
 * Hook for handling form submissions with automatic validation feedback
 *
 * @example
 * const { handleSubmit, isSubmitting, formError } = useFormSubmit(
 *   async (formData) => {
 *     await api.register(formData);
 *   },
 *   {
 *     successMessage: 'Registration successful!',
 *     onSuccess: () => router.push('/dashboard'),
 *   }
 * );
 *
 * <form onSubmit={handleSubmit(onSubmit)}>
 *   {formError && <InlineError message={formError} />}
 *   ...
 * </form>
 */
export function useFormSubmit<TData>(
  submitFn: (data: TData) => Promise<void>,
  options: Omit<UseAsyncActionOptions<void>, 'onSuccess'> & {
    onSuccess?: () => void;
  } = {}
) {
  const [formError, setFormError] = useState<string | null>(null);

  const { execute, isLoading, reset } = useAsyncAction(
    async () => {
      // This will be replaced by actual call
      throw new Error('Not initialized');
    },
    {
      ...options,
      onError: (error) => {
        setFormError(getErrorMessage(error));
        options.onError?.(error);
      },
      onSuccess: () => {
        setFormError(null);
        options.onSuccess?.();
      },
    }
  );

  const handleSubmit = useCallback(
    (onSubmit: (data: TData) => Promise<void>) => {
      return async (data: TData) => {
        setFormError(null);
        try {
          await onSubmit(data);
          if (options.successMessage && options.showToast !== false) {
            toast.success(options.successMessage);
          }
          options.onSuccess?.();
        } catch (err) {
          const error = err instanceof Error ? err : new Error(String(err));
          setFormError(getErrorMessage(error));
          if (options.showToast !== false) {
            toast.error(
              options.errorMessage || 'Submission failed',
              getErrorMessage(error)
            );
          }
          options.onError?.(error);
        }
      };
    },
    [options]
  );

  const clearError = useCallback(() => {
    setFormError(null);
  }, []);

  return {
    handleSubmit,
    isSubmitting: isLoading,
    formError,
    clearError,
    reset,
  };
}

/**
 * Hook for handling optimistic updates with rollback on error
 *
 * @example
 * const { execute, isPending } = useOptimisticAction(
 *   // Optimistic update
 *   (newValue) => setItems([...items, newValue]),
 *   // Rollback on error
 *   (newValue) => setItems(items.filter(i => i.id !== newValue.id)),
 *   // Actual API call
 *   (newValue) => api.addItem(newValue)
 * );
 */
export function useOptimisticAction<T>(
  optimisticUpdate: (value: T) => void,
  rollback: (value: T) => void,
  action: (value: T) => Promise<void>,
  options: { showToast?: boolean; errorMessage?: string } = {}
) {
  const [isPending, setIsPending] = useState(false);

  const execute = useCallback(
    async (value: T) => {
      setIsPending(true);

      // Apply optimistic update immediately
      optimisticUpdate(value);

      try {
        await action(value);
      } catch (err) {
        // Rollback on error
        rollback(value);

        if (options.showToast !== false) {
          const error = err instanceof Error ? err : new Error(String(err));
          toast.error(
            options.errorMessage || 'Action failed',
            getErrorMessage(error)
          );
        }
      } finally {
        setIsPending(false);
      }
    },
    [optimisticUpdate, rollback, action, options]
  );

  return { execute, isPending };
}
