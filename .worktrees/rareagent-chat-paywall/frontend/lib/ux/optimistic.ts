/**
 * @fileoverview Optimistic UI Utilities
 *
 * Helpers for implementing optimistic updates that provide immediate
 * feedback while async operations complete in the background.
 *
 * @module lib/ux/optimistic
 *
 * @example
 * // Basic optimistic update
 * const { execute, isPending, optimisticData } = useOptimisticUpdate({
 *   data: todos,
 *   mutationFn: updateTodo,
 *   optimisticUpdate: (todos, newTodo) => [...todos, newTodo],
 * });
 *
 * @example
 * // With React Query
 * const mutation = useOptimisticMutation({
 *   mutationFn: updateItem,
 *   queryKey: ['items'],
 *   optimisticUpdate: (oldItems, newItem) =>
 *     oldItems.map(item => item.id === newItem.id ? newItem : item),
 * });
 */

import * as React from 'react';

// ============================================================================
// Types
// ============================================================================

export interface OptimisticState<T> {
  /** Current data (may include optimistic updates) */
  data: T;
  /** Original data before optimistic update */
  originalData: T;
  /** Whether an optimistic update is in progress */
  isPending: boolean;
  /** Error from failed operation */
  error: Error | null;
  /** Number of pending operations */
  pendingCount: number;
}

export interface OptimisticUpdateOptions<T, V> {
  /** Initial/current data */
  data: T;
  /** Function to perform the actual mutation */
  mutationFn: (variables: V) => Promise<T>;
  /** Function to compute optimistic data */
  optimisticUpdate: (currentData: T, variables: V) => T;
  /** Called when mutation succeeds */
  onSuccess?: (data: T, variables: V) => void;
  /** Called when mutation fails */
  onError?: (error: Error, variables: V, rollbackData: T) => void;
  /** Called after mutation completes (success or failure) */
  onSettled?: (data: T | undefined, error: Error | null, variables: V) => void;
}

export interface OptimisticQueueItem<T, V> {
  id: string;
  variables: V;
  optimisticData: T;
  previousData: T;
  timestamp: number;
}

// ============================================================================
// useOptimisticUpdate Hook
// ============================================================================

/**
 * Hook for optimistic updates with automatic rollback on failure.
 *
 * @example
 * const { execute, data, isPending, error } = useOptimisticUpdate({
 *   data: items,
 *   mutationFn: async (item) => {
 *     const response = await fetch('/api/items', {
 *       method: 'POST',
 *       body: JSON.stringify(item),
 *     });
 *     return response.json();
 *   },
 *   optimisticUpdate: (items, newItem) => [...items, newItem],
 * });
 *
 * const handleAdd = () => {
 *   execute({ id: 'temp', name: 'New Item' });
 * };
 */
export function useOptimisticUpdate<T, V>({
  data: initialData,
  mutationFn,
  optimisticUpdate,
  onSuccess,
  onError,
  onSettled,
}: OptimisticUpdateOptions<T, V>) {
  const [state, setState] = React.useState<OptimisticState<T>>({
    data: initialData,
    originalData: initialData,
    isPending: false,
    error: null,
    pendingCount: 0,
  });

  // Sync with external data changes
  React.useEffect(() => {
    if (!state.isPending) {
      setState((s) => ({
        ...s,
        data: initialData,
        originalData: initialData,
      }));
    }
  }, [initialData, state.isPending]);

  const execute = React.useCallback(
    async (variables: V): Promise<T | void> => {
      const previousData = state.data;

      // Apply optimistic update immediately
      const optimisticData = optimisticUpdate(previousData, variables);
      setState((s) => ({
        ...s,
        data: optimisticData,
        isPending: true,
        pendingCount: s.pendingCount + 1,
        error: null,
      }));

      try {
        // Perform actual mutation
        const result = await mutationFn(variables);

        setState((s) => ({
          ...s,
          data: result,
          originalData: result,
          pendingCount: s.pendingCount - 1,
          isPending: s.pendingCount - 1 > 0,
        }));

        onSuccess?.(result, variables);
        onSettled?.(result, null, variables);

        return result;
      } catch (error) {
        // Rollback on failure
        setState((s) => ({
          ...s,
          data: previousData,
          pendingCount: s.pendingCount - 1,
          isPending: s.pendingCount - 1 > 0,
          error: error as Error,
        }));

        onError?.(error as Error, variables, previousData);
        onSettled?.(undefined, error as Error, variables);
      }
    },
    [state.data, mutationFn, optimisticUpdate, onSuccess, onError, onSettled]
  );

  const reset = React.useCallback(() => {
    setState((s) => ({
      ...s,
      data: s.originalData,
      isPending: false,
      error: null,
      pendingCount: 0,
    }));
  }, []);

  return {
    execute,
    reset,
    data: state.data,
    originalData: state.originalData,
    isPending: state.isPending,
    error: state.error,
    pendingCount: state.pendingCount,
  };
}

// ============================================================================
// useOptimisticList Hook
// ============================================================================

export interface OptimisticListOptions<T> {
  /** Initial list data */
  items: T[];
  /** Function to get item ID */
  getId: (item: T) => string;
  /** Add mutation function */
  addFn?: (item: T) => Promise<T>;
  /** Update mutation function */
  updateFn?: (item: T) => Promise<T>;
  /** Remove mutation function */
  removeFn?: (id: string) => Promise<void>;
  /** Callbacks */
  onError?: (error: Error, action: string) => void;
}

/**
 * Hook for optimistic list operations (add, update, remove).
 *
 * @example
 * const { items, add, update, remove, isPending } = useOptimisticList({
 *   items: todos,
 *   getId: (todo) => todo.id,
 *   addFn: createTodo,
 *   updateFn: updateTodo,
 *   removeFn: deleteTodo,
 * });
 */
export function useOptimisticList<T>({
  items: initialItems,
  getId,
  addFn,
  updateFn,
  removeFn,
  onError,
}: OptimisticListOptions<T>) {
  const [items, setItems] = React.useState<T[]>(initialItems);
  const [pendingIds, setPendingIds] = React.useState<Set<string>>(new Set());
  const [removingIds, setRemovingIds] = React.useState<Set<string>>(new Set());

  // Sync with external changes
  React.useEffect(() => {
    if (pendingIds.size === 0 && removingIds.size === 0) {
      setItems(initialItems);
    }
  }, [initialItems, pendingIds.size, removingIds.size]);

  const add = React.useCallback(
    async (item: T): Promise<void> => {
      if (!addFn) return;

      const tempId = getId(item);
      setPendingIds((s) => new Set(s).add(tempId));
      setItems((s) => [...s, item]);

      try {
        const result = await addFn(item);
        setItems((s) => s.map((i) => (getId(i) === tempId ? result : i)));
      } catch (error) {
        setItems((s) => s.filter((i) => getId(i) !== tempId));
        onError?.(error as Error, 'add');
      } finally {
        setPendingIds((s) => {
          const next = new Set(s);
          next.delete(tempId);
          return next;
        });
      }
    },
    [addFn, getId, onError]
  );

  const update = React.useCallback(
    async (item: T): Promise<void> => {
      if (!updateFn) return;

      const id = getId(item);
      const previousItem = items.find((i) => getId(i) === id);
      if (!previousItem) return;

      setPendingIds((s) => new Set(s).add(id));
      setItems((s) => s.map((i) => (getId(i) === id ? item : i)));

      try {
        const result = await updateFn(item);
        setItems((s) => s.map((i) => (getId(i) === id ? result : i)));
      } catch (error) {
        setItems((s) => s.map((i) => (getId(i) === id ? previousItem : i)));
        onError?.(error as Error, 'update');
      } finally {
        setPendingIds((s) => {
          const next = new Set(s);
          next.delete(id);
          return next;
        });
      }
    },
    [items, updateFn, getId, onError]
  );

  const remove = React.useCallback(
    async (id: string): Promise<void> => {
      if (!removeFn) return;

      const previousItem = items.find((i) => getId(i) === id);
      if (!previousItem) return;

      setRemovingIds((s) => new Set(s).add(id));
      setItems((s) => s.filter((i) => getId(i) !== id));

      try {
        await removeFn(id);
      } catch (error) {
        setItems((s) => [...s, previousItem]);
        onError?.(error as Error, 'remove');
      } finally {
        setRemovingIds((s) => {
          const next = new Set(s);
          next.delete(id);
          return next;
        });
      }
    },
    [items, removeFn, getId, onError]
  );

  const isItemPending = React.useCallback(
    (id: string) => pendingIds.has(id) || removingIds.has(id),
    [pendingIds, removingIds]
  );

  return {
    items,
    add,
    update,
    remove,
    isPending: pendingIds.size > 0 || removingIds.size > 0,
    pendingIds: Array.from(pendingIds),
    removingIds: Array.from(removingIds),
    isItemPending,
  };
}

// ============================================================================
// useOptimisticToggle Hook
// ============================================================================

export interface OptimisticToggleOptions {
  /** Initial value */
  initialValue: boolean;
  /** Toggle mutation function */
  toggleFn: (newValue: boolean) => Promise<boolean>;
  /** Called on error */
  onError?: (error: Error) => void;
}

/**
 * Hook for optimistic toggle operations.
 *
 * @example
 * const { value, toggle, isPending } = useOptimisticToggle({
 *   initialValue: isSubscribed,
 *   toggleFn: async (newValue) => {
 *     await updateSubscription(newValue);
 *     return newValue;
 *   },
 * });
 */
export function useOptimisticToggle({
  initialValue,
  toggleFn,
  onError,
}: OptimisticToggleOptions) {
  const [value, setValue] = React.useState(initialValue);
  const [isPending, setIsPending] = React.useState(false);

  // Sync with external changes
  React.useEffect(() => {
    if (!isPending) {
      setValue(initialValue);
    }
  }, [initialValue, isPending]);

  const toggle = React.useCallback(async (): Promise<void> => {
    const previousValue = value;
    const newValue = !value;

    setValue(newValue);
    setIsPending(true);

    try {
      const result = await toggleFn(newValue);
      setValue(result);
    } catch (error) {
      setValue(previousValue);
      onError?.(error as Error);
    } finally {
      setIsPending(false);
    }
  }, [value, toggleFn, onError]);

  const set = React.useCallback(
    async (newValue: boolean): Promise<void> => {
      if (newValue === value) return;

      const previousValue = value;
      setValue(newValue);
      setIsPending(true);

      try {
        const result = await toggleFn(newValue);
        setValue(result);
      } catch (error) {
        setValue(previousValue);
        onError?.(error as Error);
      } finally {
        setIsPending(false);
      }
    },
    [value, toggleFn, onError]
  );

  return { value, toggle, set, isPending };
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Create a temporary ID for optimistic items.
 */
export function createTempId(prefix: string = 'temp'): string {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

/**
 * Check if an ID is a temporary optimistic ID.
 */
export function isTempId(id: string, prefix: string = 'temp'): boolean {
  return id.startsWith(`${prefix}_`);
}

/**
 * Replace a temporary ID with a real one in a list.
 */
export function replaceTempId<T extends { id: string }>(
  items: T[],
  tempId: string,
  realId: string
): T[] {
  return items.map((item) =>
    item.id === tempId ? { ...item, id: realId } : item
  );
}

/**
 * Merge optimistic updates with server data.
 */
export function mergeOptimisticData<T extends { id: string }>(
  serverData: T[],
  optimisticItems: T[],
  getId: (item: T) => string = (item) => item.id
): T[] {
  const serverIds = new Set(serverData.map(getId));
  const optimisticOnly = optimisticItems.filter(
    (item) => isTempId(getId(item)) || !serverIds.has(getId(item))
  );
  return [...serverData, ...optimisticOnly];
}
