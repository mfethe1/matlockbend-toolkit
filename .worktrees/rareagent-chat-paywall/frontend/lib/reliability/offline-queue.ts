/**
 * @fileoverview Offline Action Queue
 *
 * Provides utilities for queuing actions when offline and
 * automatically syncing them when back online.
 *
 * @module lib/reliability/offline-queue
 *
 * @example
 * const queue = createOfflineQueue({
 *   onSync: async (action) => {
 *     await api.post(action.endpoint, action.data);
 *   },
 * });
 *
 * // Queue action when offline
 * queue.enqueue({ endpoint: '/api/tickets', data: { title: 'New ticket' } });
 */

import { useState, useEffect, useCallback, useRef } from 'react';

/**
 * Queued action interface
 */
export interface QueuedAction<T = unknown> {
  /** Unique action ID */
  id: string;
  /** Action type/name */
  type: string;
  /** Action payload */
  payload: T;
  /** Timestamp when action was queued */
  queuedAt: number;
  /** Number of sync attempts */
  attempts: number;
  /** Last error message if sync failed */
  lastError?: string;
  /** Priority (higher = more important) */
  priority?: number;
  /** Custom metadata */
  metadata?: Record<string, unknown>;
}

/**
 * Queue configuration
 */
export interface OfflineQueueConfig<T = unknown> {
  /** Storage key for persistence */
  storageKey?: string;
  /** Maximum queue size */
  maxSize?: number;
  /** Maximum retry attempts per action */
  maxAttempts?: number;
  /** Delay between retries (ms) */
  retryDelay?: number;
  /** Process actions in order or parallel */
  processMode?: 'serial' | 'parallel';
  /** Maximum concurrent actions for parallel mode */
  concurrency?: number;
  /** Sync handler function */
  onSync: (action: QueuedAction<T>) => Promise<void>;
  /** Called when action synced successfully */
  onSyncSuccess?: (action: QueuedAction<T>) => void;
  /** Called when action sync fails */
  onSyncError?: (action: QueuedAction<T>, error: Error) => void;
  /** Called when action permanently fails */
  onSyncFailed?: (action: QueuedAction<T>) => void;
  /** Called when queue changes */
  onQueueChange?: (queue: QueuedAction<T>[]) => void;
}

/**
 * Queue state
 */
export interface QueueState<T = unknown> {
  /** Queued actions */
  queue: QueuedAction<T>[];
  /** Currently syncing */
  isSyncing: boolean;
  /** Number of pending actions */
  pendingCount: number;
  /** Number of failed actions */
  failedCount: number;
}

/**
 * Generate unique ID
 */
function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

/**
 * Load queue from storage
 */
function loadFromStorage<T>(key: string): QueuedAction<T>[] {
  if (typeof window === 'undefined') return [];

  try {
    const stored = localStorage.getItem(key);
    if (stored) {
      return JSON.parse(stored);
    }
  } catch {
    // Ignore storage errors
  }
  return [];
}

/**
 * Save queue to storage
 */
function saveToStorage<T>(key: string, queue: QueuedAction<T>[]): void {
  if (typeof window === 'undefined') return;

  try {
    localStorage.setItem(key, JSON.stringify(queue));
  } catch {
    // Ignore storage errors (e.g., quota exceeded)
  }
}

/**
 * Create an offline action queue
 *
 * @example
 * const queue = createOfflineQueue({
 *   storageKey: 'my-app-queue',
 *   onSync: async (action) => {
 *     if (action.type === 'CREATE_TICKET') {
 *       await ticketApi.create(action.payload);
 *     }
 *   },
 *   onSyncSuccess: (action) => {
 *     toast.success(`${action.type} synced successfully`);
 *   },
 * });
 *
 * // Enqueue an action
 * queue.enqueue({
 *   type: 'CREATE_TICKET',
 *   payload: { title: 'Bug report', description: '...' },
 * });
 *
 * // Manually trigger sync
 * await queue.sync();
 */
export function createOfflineQueue<T = unknown>(
  config: OfflineQueueConfig<T>
): {
  /** Enqueue a new action */
  enqueue: (action: Omit<QueuedAction<T>, 'id' | 'queuedAt' | 'attempts'>) => string;
  /** Remove an action from queue */
  remove: (id: string) => boolean;
  /** Clear all actions */
  clear: () => void;
  /** Get current queue */
  getQueue: () => QueuedAction<T>[];
  /** Get queue state */
  getState: () => QueueState<T>;
  /** Manually trigger sync */
  sync: () => Promise<void>;
  /** Check if queue has pending actions */
  hasPending: () => boolean;
  /** Subscribe to queue changes */
  subscribe: (listener: (state: QueueState<T>) => void) => () => void;
} {
  const {
    storageKey = 'offline-queue',
    maxSize = 100,
    maxAttempts = 3,
    retryDelay = 1000,
    processMode = 'serial',
    concurrency = 3,
    onSync,
    onSyncSuccess,
    onSyncError,
    onSyncFailed,
    onQueueChange,
  } = config;

  let queue: QueuedAction<T>[] = loadFromStorage<T>(storageKey);
  let isSyncing = false;
  const listeners = new Set<(state: QueueState<T>) => void>();

  const getState = (): QueueState<T> => ({
    queue: [...queue],
    isSyncing,
    pendingCount: queue.filter((a) => a.attempts < maxAttempts).length,
    failedCount: queue.filter((a) => a.attempts >= maxAttempts).length,
  });

  const notify = () => {
    const state = getState();
    listeners.forEach((listener) => listener(state));
    onQueueChange?.(queue);
    saveToStorage(storageKey, queue);
  };

  const enqueue = (
    action: Omit<QueuedAction<T>, 'id' | 'queuedAt' | 'attempts'>
  ): string => {
    if (queue.length >= maxSize) {
      // Remove oldest low-priority item
      const sorted = [...queue].sort((a, b) => {
        const priorityDiff = (b.priority ?? 0) - (a.priority ?? 0);
        if (priorityDiff !== 0) return priorityDiff;
        return a.queuedAt - b.queuedAt;
      });
      queue = sorted.slice(0, maxSize - 1);
    }

    const id = generateId();
    const queuedAction: QueuedAction<T> = {
      ...action,
      id,
      queuedAt: Date.now(),
      attempts: 0,
    };

    // Insert by priority
    const insertIndex = queue.findIndex(
      (a) => (a.priority ?? 0) < (queuedAction.priority ?? 0)
    );
    if (insertIndex === -1) {
      queue.push(queuedAction);
    } else {
      queue.splice(insertIndex, 0, queuedAction);
    }

    notify();
    return id;
  };

  const remove = (id: string): boolean => {
    const index = queue.findIndex((a) => a.id === id);
    if (index !== -1) {
      queue.splice(index, 1);
      notify();
      return true;
    }
    return false;
  };

  const clear = (): void => {
    queue = [];
    notify();
  };

  const processAction = async (action: QueuedAction<T>): Promise<boolean> => {
    try {
      await onSync(action);
      onSyncSuccess?.(action);
      return true;
    } catch (error) {
      const err = error instanceof Error ? error : new Error(String(error));
      action.attempts++;
      action.lastError = err.message;

      onSyncError?.(action, err);

      if (action.attempts >= maxAttempts) {
        onSyncFailed?.(action);
      }

      return false;
    }
  };

  const syncSerial = async (): Promise<void> => {
    const pending = queue.filter((a) => a.attempts < maxAttempts);

    for (const action of pending) {
      const success = await processAction(action);

      if (success) {
        queue = queue.filter((a) => a.id !== action.id);
      }

      notify();

      if (!success && action.attempts < maxAttempts) {
        // Wait before next attempt
        await new Promise((r) => setTimeout(r, retryDelay));
      }
    }
  };

  const syncParallel = async (): Promise<void> => {
    const pending = queue.filter((a) => a.attempts < maxAttempts);

    // Process in batches
    for (let i = 0; i < pending.length; i += concurrency) {
      const batch = pending.slice(i, i + concurrency);

      const results = await Promise.all(
        batch.map(async (action) => ({
          action,
          success: await processAction(action),
        }))
      );

      // Remove successful actions
      const successIds = results
        .filter((r) => r.success)
        .map((r) => r.action.id);

      queue = queue.filter((a) => !successIds.includes(a.id));
      notify();
    }
  };

  const sync = async (): Promise<void> => {
    if (isSyncing) return;

    isSyncing = true;
    notify();

    try {
      if (processMode === 'serial') {
        await syncSerial();
      } else {
        await syncParallel();
      }
    } finally {
      isSyncing = false;
      notify();
    }
  };

  const subscribe = (listener: (state: QueueState<T>) => void): (() => void) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  };

  return {
    enqueue,
    remove,
    clear,
    getQueue: () => [...queue],
    getState,
    sync,
    hasPending: () => queue.some((a) => a.attempts < maxAttempts),
    subscribe,
  };
}

/**
 * Hook to use an offline queue with automatic online/offline sync
 *
 * @example
 * function TicketForm() {
 *   const { enqueue, queue, isSyncing, pendingCount } = useOfflineQueue({
 *     onSync: async (action) => {
 *       await ticketApi.create(action.payload);
 *     },
 *   });
 *
 *   const handleSubmit = (data) => {
 *     if (navigator.onLine) {
 *       await ticketApi.create(data);
 *     } else {
 *       enqueue({ type: 'CREATE_TICKET', payload: data });
 *       toast.info('Ticket will be created when you\'re back online');
 *     }
 *   };
 *
 *   return (
 *     <form onSubmit={handleSubmit}>
 *       {pendingCount > 0 && (
 *         <Badge>{pendingCount} pending</Badge>
 *       )}
 *       ...
 *     </form>
 *   );
 * }
 */
export function useOfflineQueue<T = unknown>(
  config: OfflineQueueConfig<T>
): QueueState<T> & {
  /** Enqueue a new action */
  enqueue: (action: Omit<QueuedAction<T>, 'id' | 'queuedAt' | 'attempts'>) => string;
  /** Remove an action from queue */
  remove: (id: string) => boolean;
  /** Clear all actions */
  clear: () => void;
  /** Manually trigger sync */
  sync: () => Promise<void>;
} {
  const queueRef = useRef(createOfflineQueue(config));
  const [state, setState] = useState<QueueState<T>>(queueRef.current.getState);

  // Subscribe to queue changes
  useEffect(() => {
    return queueRef.current.subscribe(setState);
  }, []);

  // Auto-sync when coming back online
  useEffect(() => {
    const handleOnline = () => {
      if (queueRef.current.hasPending()) {
        queueRef.current.sync();
      }
    };

    window.addEventListener('online', handleOnline);
    return () => window.removeEventListener('online', handleOnline);
  }, []);

  // Sync on mount if online and has pending
  useEffect(() => {
    if (navigator.onLine && queueRef.current.hasPending()) {
      queueRef.current.sync();
    }
  }, []);

  const enqueue = useCallback(
    (action: Omit<QueuedAction<T>, 'id' | 'queuedAt' | 'attempts'>) =>
      queueRef.current.enqueue(action),
    []
  );

  const remove = useCallback((id: string) => queueRef.current.remove(id), []);

  const clear = useCallback(() => queueRef.current.clear(), []);

  const sync = useCallback(() => queueRef.current.sync(), []);

  return {
    ...state,
    enqueue,
    remove,
    clear,
    sync,
  };
}

/**
 * Create a function that queues calls when offline
 *
 * @example
 * const createTicket = withOfflineQueue(
 *   async (data: TicketData) => {
 *     const response = await api.post('/tickets', data);
 *     return response.data;
 *   },
 *   {
 *     type: 'CREATE_TICKET',
 *     onQueued: () => toast.info('Will sync when online'),
 *   }
 * );
 *
 * // Works online or offline
 * await createTicket({ title: 'Bug', description: '...' });
 */
export function withOfflineQueue<TArgs extends unknown[], TResult>(
  fn: (...args: TArgs) => Promise<TResult>,
  options: {
    type: string;
    queue: ReturnType<typeof createOfflineQueue>;
    onQueued?: (args: TArgs) => void;
    checkOnline?: () => boolean;
  }
): (...args: TArgs) => Promise<TResult | string> {
  const { type, queue, onQueued, checkOnline = () => navigator.onLine } = options;

  return async (...args: TArgs): Promise<TResult | string> => {
    if (checkOnline()) {
      return fn(...args);
    }

    // Queue for later
    const id = queue.enqueue({
      type,
      payload: args as unknown,
    });

    onQueued?.(args);

    return id;
  };
}
