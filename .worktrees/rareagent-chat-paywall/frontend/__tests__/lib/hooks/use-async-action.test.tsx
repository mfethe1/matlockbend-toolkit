/**
 * @fileoverview Tests for async action hooks
 */

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  useAsyncAction,
  useFormSubmit,
  useOptimisticAction,
} from '@/lib/hooks/use-async-action';
import { toast } from '@/components/ui/use-toast';

// Mock the toast
jest.mock('@/components/ui/use-toast', () => ({
  toast: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

// Mock utils
jest.mock('@/lib/utils', () => ({
  getErrorMessage: (error: Error) => error.message,
}));

const mockToast = toast as jest.Mocked<typeof toast>;

describe('useAsyncAction', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('initial state', () => {
    it('should have correct initial state', () => {
      const { result } = renderHook(() =>
        useAsyncAction(async () => 'result')
      );

      expect(result.current.data).toBeNull();
      expect(result.current.error).toBeNull();
      expect(result.current.isLoading).toBe(false);
      expect(result.current.isSuccess).toBe(false);
      expect(result.current.isError).toBe(false);
    });
  });

  describe('successful execution', () => {
    it('should execute action and return data', async () => {
      const mockAction = jest.fn().mockResolvedValue('success data');

      const { result } = renderHook(() =>
        useAsyncAction(mockAction)
      );

      let returnValue: string | null = null;

      await act(async () => {
        returnValue = await result.current.execute();
      });

      expect(returnValue).toBe('success data');
      expect(result.current.data).toBe('success data');
      expect(result.current.isSuccess).toBe(true);
      expect(result.current.isLoading).toBe(false);
      expect(result.current.isError).toBe(false);
    });

    it('should set isLoading during execution', async () => {
      let resolveAction: (value: string) => void;
      const mockAction = jest.fn().mockImplementation(
        () => new Promise<string>((resolve) => {
          resolveAction = resolve;
        })
      );

      const { result } = renderHook(() =>
        useAsyncAction(mockAction)
      );

      // Start execution
      let executePromise: Promise<string | null>;
      act(() => {
        executePromise = result.current.execute();
      });

      // Should be loading
      expect(result.current.isLoading).toBe(true);

      // Resolve the action
      await act(async () => {
        resolveAction!('done');
        await executePromise;
      });

      expect(result.current.isLoading).toBe(false);
    });

    it('should show success toast when configured', async () => {
      const mockAction = jest.fn().mockResolvedValue('data');

      const { result } = renderHook(() =>
        useAsyncAction(mockAction, { successMessage: 'Action completed!' })
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(mockToast.success).toHaveBeenCalledWith('Action completed!');
    });

    it('should call onSuccess callback', async () => {
      const mockAction = jest.fn().mockResolvedValue('callback data');
      const onSuccess = jest.fn();

      const { result } = renderHook(() =>
        useAsyncAction(mockAction, { onSuccess })
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(onSuccess).toHaveBeenCalledWith('callback data');
    });
  });

  describe('failed execution', () => {
    it('should handle errors', async () => {
      const error = new Error('Action failed');
      const mockAction = jest.fn().mockRejectedValue(error);

      const { result } = renderHook(() =>
        useAsyncAction(mockAction)
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(result.current.data).toBeNull();
      expect(result.current.error).toEqual(error);
      expect(result.current.isError).toBe(true);
      expect(result.current.isSuccess).toBe(false);
    });

    it('should return null on error', async () => {
      const mockAction = jest.fn().mockRejectedValue(new Error('Failed'));

      const { result } = renderHook(() =>
        useAsyncAction(mockAction)
      );

      let returnValue: unknown;

      await act(async () => {
        returnValue = await result.current.execute();
      });

      expect(returnValue).toBeNull();
    });

    it('should show error toast when configured', async () => {
      const mockAction = jest.fn().mockRejectedValue(new Error('Custom error'));

      const { result } = renderHook(() =>
        useAsyncAction(mockAction, { showToast: true })
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(mockToast.error).toHaveBeenCalled();
    });

    it('should use custom error message', async () => {
      const mockAction = jest.fn().mockRejectedValue(new Error('Internal error'));

      const { result } = renderHook(() =>
        useAsyncAction(mockAction, { errorMessage: 'Something went wrong' })
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(mockToast.error).toHaveBeenCalledWith(
        'Something went wrong',
        'Internal error'
      );
    });

    it('should call onError callback', async () => {
      const error = new Error('Error for callback');
      const mockAction = jest.fn().mockRejectedValue(error);
      const onError = jest.fn();

      const { result } = renderHook(() =>
        useAsyncAction(mockAction, { onError })
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(onError).toHaveBeenCalledWith(error);
    });

    it('should convert non-Error throws to Error', async () => {
      const mockAction = jest.fn().mockRejectedValue('string error');

      const { result } = renderHook(() =>
        useAsyncAction(mockAction)
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(result.current.error).toBeInstanceOf(Error);
      expect(result.current.error?.message).toBe('string error');
    });
  });

  describe('toast configuration', () => {
    it('should not show toast when showToast is false', async () => {
      const mockAction = jest.fn().mockResolvedValue('data');

      const { result } = renderHook(() =>
        useAsyncAction(mockAction, {
          successMessage: 'Success',
          showToast: false,
        })
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(mockToast.success).not.toHaveBeenCalled();
    });
  });

  describe('reset', () => {
    it('should reset state to initial values', async () => {
      const mockAction = jest.fn().mockResolvedValue('data');

      const { result } = renderHook(() =>
        useAsyncAction(mockAction)
      );

      await act(async () => {
        await result.current.execute();
      });

      expect(result.current.isSuccess).toBe(true);

      act(() => {
        result.current.reset();
      });

      expect(result.current.data).toBeNull();
      expect(result.current.error).toBeNull();
      expect(result.current.isLoading).toBe(false);
      expect(result.current.isSuccess).toBe(false);
      expect(result.current.isError).toBe(false);
    });
  });
});

describe('useFormSubmit', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should handle successful form submission', async () => {
    const submitFn = jest.fn().mockResolvedValue(undefined);
    const onSuccess = jest.fn();

    const { result } = renderHook(() =>
      useFormSubmit(submitFn, {
        successMessage: 'Form submitted!',
        onSuccess,
      })
    );

    const handleSubmit = result.current.handleSubmit(submitFn);

    await act(async () => {
      await handleSubmit({ name: 'test' });
    });

    expect(submitFn).toHaveBeenCalledWith({ name: 'test' });
    expect(onSuccess).toHaveBeenCalled();
    expect(mockToast.success).toHaveBeenCalledWith('Form submitted!');
    expect(result.current.formError).toBeNull();
  });

  it('should handle form submission error', async () => {
    const submitFn = jest.fn().mockRejectedValue(new Error('Validation failed'));
    const onError = jest.fn();

    const { result } = renderHook(() =>
      useFormSubmit(submitFn, { onError })
    );

    const handleSubmit = result.current.handleSubmit(submitFn);

    await act(async () => {
      await handleSubmit({ name: 'test' });
    });

    expect(result.current.formError).toBe('Validation failed');
    expect(onError).toHaveBeenCalled();
    expect(mockToast.error).toHaveBeenCalled();
  });

  it('should clear error before new submission', async () => {
    const submitFn = jest.fn()
      .mockRejectedValueOnce(new Error('First error'))
      .mockResolvedValueOnce(undefined);

    const { result } = renderHook(() =>
      useFormSubmit(submitFn)
    );

    const handleSubmit = result.current.handleSubmit(submitFn);

    // First submission fails
    await act(async () => {
      await handleSubmit({ name: 'test' });
    });

    expect(result.current.formError).toBe('First error');

    // Second submission succeeds
    await act(async () => {
      await handleSubmit({ name: 'test' });
    });

    expect(result.current.formError).toBeNull();
  });

  it('should provide clearError function', async () => {
    const submitFn = jest.fn().mockRejectedValue(new Error('Error'));

    const { result } = renderHook(() =>
      useFormSubmit(submitFn)
    );

    const handleSubmit = result.current.handleSubmit(submitFn);

    await act(async () => {
      await handleSubmit({});
    });

    expect(result.current.formError).toBe('Error');

    act(() => {
      result.current.clearError();
    });

    expect(result.current.formError).toBeNull();
  });
});

describe('useOptimisticAction', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should apply optimistic update immediately', async () => {
    const optimisticUpdate = jest.fn();
    const rollback = jest.fn();
    const action = jest.fn().mockResolvedValue(undefined);

    const { result } = renderHook(() =>
      useOptimisticAction(optimisticUpdate, rollback, action)
    );

    await act(async () => {
      await result.current.execute({ id: '123', name: 'new item' });
    });

    expect(optimisticUpdate).toHaveBeenCalledWith({ id: '123', name: 'new item' });
    expect(rollback).not.toHaveBeenCalled();
  });

  it('should rollback on error', async () => {
    const optimisticUpdate = jest.fn();
    const rollback = jest.fn();
    const action = jest.fn().mockRejectedValue(new Error('Failed'));

    const { result } = renderHook(() =>
      useOptimisticAction(optimisticUpdate, rollback, action)
    );

    await act(async () => {
      await result.current.execute({ id: '123' });
    });

    expect(optimisticUpdate).toHaveBeenCalled();
    expect(rollback).toHaveBeenCalledWith({ id: '123' });
  });

  it('should show error toast on failure', async () => {
    const optimisticUpdate = jest.fn();
    const rollback = jest.fn();
    const action = jest.fn().mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() =>
      useOptimisticAction(optimisticUpdate, rollback, action, {
        showToast: true,
      })
    );

    await act(async () => {
      await result.current.execute({ id: '123' });
    });

    expect(mockToast.error).toHaveBeenCalled();
  });

  it('should not show toast when disabled', async () => {
    const action = jest.fn().mockRejectedValue(new Error('Error'));

    const { result } = renderHook(() =>
      useOptimisticAction(jest.fn(), jest.fn(), action, {
        showToast: false,
      })
    );

    await act(async () => {
      await result.current.execute({});
    });

    expect(mockToast.error).not.toHaveBeenCalled();
  });

  it('should track pending state', async () => {
    let resolveAction: () => void;
    const action = jest.fn().mockImplementation(
      () => new Promise<void>((resolve) => {
        resolveAction = resolve;
      })
    );

    const { result } = renderHook(() =>
      useOptimisticAction(jest.fn(), jest.fn(), action)
    );

    expect(result.current.isPending).toBe(false);

    let executePromise: Promise<void>;
    act(() => {
      executePromise = result.current.execute({});
    });

    expect(result.current.isPending).toBe(true);

    await act(async () => {
      resolveAction!();
      await executePromise;
    });

    expect(result.current.isPending).toBe(false);
  });

  it('should use custom error message', async () => {
    const action = jest.fn().mockRejectedValue(new Error('Internal error'));

    const { result } = renderHook(() =>
      useOptimisticAction(jest.fn(), jest.fn(), action, {
        errorMessage: 'Could not save changes',
      })
    );

    await act(async () => {
      await result.current.execute({});
    });

    expect(mockToast.error).toHaveBeenCalledWith(
      'Could not save changes',
      'Internal error'
    );
  });
});
