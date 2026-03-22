/**
 * @fileoverview Tests for offline queue utility
 */

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  createOfflineQueue,
  useOfflineQueue,
  withOfflineQueue,
  type QueuedAction,
} from '@/lib/reliability/offline-queue';

describe('createOfflineQueue', () => {
  const localStorageMock = (() => {
    let store: Record<string, string> = {};
    return {
      getItem: (key: string) => store[key] ?? null,
      setItem: (key: string, value: string) => {
        store[key] = value;
      },
      removeItem: (key: string) => {
        delete store[key];
      },
      clear: () => {
        store = {};
      },
    };
  })();

  beforeEach(() => {
    localStorageMock.clear();
    Object.defineProperty(window, 'localStorage', {
      value: localStorageMock,
      writable: true,
    });
  });

  describe('enqueue', () => {
    it('should add action to queue', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      const id = queue.enqueue({ type: 'TEST', payload: { foo: 'bar' } });

      expect(id).toBeDefined();
      expect(queue.getQueue()).toHaveLength(1);
      expect(queue.getQueue()[0].type).toBe('TEST');
      expect(queue.getQueue()[0].payload).toEqual({ foo: 'bar' });
    });

    it('should generate unique IDs', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      const id1 = queue.enqueue({ type: 'TEST', payload: {} });
      const id2 = queue.enqueue({ type: 'TEST', payload: {} });

      expect(id1).not.toBe(id2);
    });

    it('should respect priority ordering', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'LOW', payload: {}, priority: 1 });
      queue.enqueue({ type: 'HIGH', payload: {}, priority: 10 });
      queue.enqueue({ type: 'MEDIUM', payload: {}, priority: 5 });

      const items = queue.getQueue();
      expect(items[0].type).toBe('HIGH');
      expect(items[1].type).toBe('MEDIUM');
      expect(items[2].type).toBe('LOW');
    });

    it('should enforce max size', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync, maxSize: 3 });

      queue.enqueue({ type: 'A', payload: {} });
      queue.enqueue({ type: 'B', payload: {} });
      queue.enqueue({ type: 'C', payload: {} });
      queue.enqueue({ type: 'D', payload: {} });

      expect(queue.getQueue()).toHaveLength(3);
    });

    it('should persist to localStorage', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({
        onSync,
        storageKey: 'test-queue',
      });

      queue.enqueue({ type: 'TEST', payload: { data: 'value' } });

      const stored = localStorage.getItem('test-queue');
      expect(stored).toBeDefined();
      const parsed = JSON.parse(stored!);
      expect(parsed).toHaveLength(1);
      expect(parsed[0].type).toBe('TEST');
    });
  });

  describe('remove', () => {
    it('should remove action by ID', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      const id = queue.enqueue({ type: 'TEST', payload: {} });
      expect(queue.getQueue()).toHaveLength(1);

      const result = queue.remove(id);

      expect(result).toBe(true);
      expect(queue.getQueue()).toHaveLength(0);
    });

    it('should return false for non-existent ID', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      const result = queue.remove('non-existent');

      expect(result).toBe(false);
    });
  });

  describe('clear', () => {
    it('should remove all actions', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'A', payload: {} });
      queue.enqueue({ type: 'B', payload: {} });
      expect(queue.getQueue()).toHaveLength(2);

      queue.clear();

      expect(queue.getQueue()).toHaveLength(0);
    });
  });

  describe('sync', () => {
    it('should call onSync for each pending action', async () => {
      const onSync = jest.fn().mockResolvedValue(undefined);
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'A', payload: { id: 1 } });
      queue.enqueue({ type: 'B', payload: { id: 2 } });

      await queue.sync();

      expect(onSync).toHaveBeenCalledTimes(2);
      expect(queue.getQueue()).toHaveLength(0);
    });

    it('should remove successfully synced actions', async () => {
      const onSync = jest.fn().mockResolvedValue(undefined);
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'TEST', payload: {} });
      expect(queue.getQueue()).toHaveLength(1);

      await queue.sync();

      expect(queue.getQueue()).toHaveLength(0);
    });

    it('should increment attempts on failure', async () => {
      const onSync = jest.fn().mockRejectedValue(new Error('Failed'));
      const queue = createOfflineQueue({
        onSync,
        maxAttempts: 3,
        retryDelay: 10,
      });

      queue.enqueue({ type: 'TEST', payload: {} });

      await queue.sync();

      const items = queue.getQueue();
      expect(items).toHaveLength(1);
      expect(items[0].attempts).toBe(1);
      expect(items[0].lastError).toBe('Failed');
    });

    it('should call onSyncSuccess for successful syncs', async () => {
      const onSync = jest.fn().mockResolvedValue(undefined);
      const onSyncSuccess = jest.fn();
      const queue = createOfflineQueue({ onSync, onSyncSuccess });

      queue.enqueue({ type: 'TEST', payload: {} });
      await queue.sync();

      expect(onSyncSuccess).toHaveBeenCalled();
    });

    it('should call onSyncError on failure', async () => {
      const error = new Error('Sync failed');
      const onSync = jest.fn().mockRejectedValue(error);
      const onSyncError = jest.fn();
      const queue = createOfflineQueue({
        onSync,
        onSyncError,
        maxAttempts: 1,
      });

      queue.enqueue({ type: 'TEST', payload: {} });
      await queue.sync();

      expect(onSyncError).toHaveBeenCalledWith(
        expect.objectContaining({ type: 'TEST' }),
        error
      );
    });

    it('should call onSyncFailed when max attempts exceeded', async () => {
      const onSync = jest.fn().mockRejectedValue(new Error('Failed'));
      const onSyncFailed = jest.fn();
      const queue = createOfflineQueue({
        onSync,
        onSyncFailed,
        maxAttempts: 1,
        retryDelay: 0,
      });

      queue.enqueue({ type: 'TEST', payload: {} });
      await queue.sync();

      expect(onSyncFailed).toHaveBeenCalled();
    });

    it('should not run concurrent syncs', async () => {
      let syncCount = 0;
      const onSync = jest.fn().mockImplementation(async () => {
        syncCount++;
        await new Promise((r) => setTimeout(r, 50));
      });
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'TEST', payload: {} });

      // Start two syncs simultaneously
      const sync1 = queue.sync();
      const sync2 = queue.sync();

      await Promise.all([sync1, sync2]);

      // Should only sync once
      expect(syncCount).toBe(1);
    });
  });

  describe('getState', () => {
    it('should return current state', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'TEST', payload: {} });

      const state = queue.getState();

      expect(state.queue).toHaveLength(1);
      expect(state.isSyncing).toBe(false);
      expect(state.pendingCount).toBe(1);
      expect(state.failedCount).toBe(0);
    });
  });

  describe('hasPending', () => {
    it('should return true when pending actions exist', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      queue.enqueue({ type: 'TEST', payload: {} });

      expect(queue.hasPending()).toBe(true);
    });

    it('should return false when no pending actions', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });

      expect(queue.hasPending()).toBe(false);
    });
  });

  describe('subscribe', () => {
    it('should notify listeners on changes', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });
      const listener = jest.fn();

      queue.subscribe(listener);
      queue.enqueue({ type: 'TEST', payload: {} });

      expect(listener).toHaveBeenCalled();
    });

    it('should return unsubscribe function', () => {
      const onSync = jest.fn();
      const queue = createOfflineQueue({ onSync });
      const listener = jest.fn();

      const unsubscribe = queue.subscribe(listener);
      unsubscribe();

      queue.enqueue({ type: 'TEST', payload: {} });

      expect(listener).not.toHaveBeenCalled();
    });
  });

  describe('parallel processing', () => {
    it('should process actions in parallel', async () => {
      const calls: number[] = [];
      const onSync = jest.fn().mockImplementation(async (action: QueuedAction<{ id: number }>) => {
        calls.push(action.payload.id);
        await new Promise((r) => setTimeout(r, 10));
      });

      const queue = createOfflineQueue({
        onSync,
        processMode: 'parallel',
        concurrency: 3,
      });

      queue.enqueue({ type: 'A', payload: { id: 1 } });
      queue.enqueue({ type: 'B', payload: { id: 2 } });
      queue.enqueue({ type: 'C', payload: { id: 3 } });

      await queue.sync();

      expect(calls).toHaveLength(3);
      expect(onSync).toHaveBeenCalledTimes(3);
    });
  });
});

describe('useOfflineQueue', () => {
  beforeEach(() => {
    localStorage.clear();
    // Mock navigator.onLine
    Object.defineProperty(navigator, 'onLine', {
      value: true,
      writable: true,
    });
  });

  it('should provide queue functions', () => {
    const onSync = jest.fn();

    const { result } = renderHook(() => useOfflineQueue({ onSync }));

    expect(result.current.enqueue).toBeDefined();
    expect(result.current.remove).toBeDefined();
    expect(result.current.clear).toBeDefined();
    expect(result.current.sync).toBeDefined();
  });

  it('should update state when queue changes', async () => {
    const onSync = jest.fn().mockResolvedValue(undefined);

    const { result } = renderHook(() => useOfflineQueue({ onSync }));

    expect(result.current.pendingCount).toBe(0);

    act(() => {
      result.current.enqueue({ type: 'TEST', payload: {} });
    });

    expect(result.current.pendingCount).toBe(1);
  });

  it('should auto-sync when coming online', async () => {
    const onSync = jest.fn().mockResolvedValue(undefined);

    // Start offline
    Object.defineProperty(navigator, 'onLine', { value: false });

    const { result } = renderHook(() => useOfflineQueue({ onSync }));

    act(() => {
      result.current.enqueue({ type: 'TEST', payload: {} });
    });

    expect(onSync).not.toHaveBeenCalled();

    // Come back online
    Object.defineProperty(navigator, 'onLine', { value: true });

    await act(async () => {
      window.dispatchEvent(new Event('online'));
      await new Promise((r) => setTimeout(r, 50));
    });

    expect(onSync).toHaveBeenCalled();
  });
});

describe('withOfflineQueue', () => {
  it('should call function when online', async () => {
    const fn = jest.fn().mockResolvedValue('result');
    const queue = createOfflineQueue({ onSync: jest.fn() });

    const wrapped = withOfflineQueue(fn, {
      type: 'TEST',
      queue,
      checkOnline: () => true,
    });

    const result = await wrapped('arg1', 'arg2');

    expect(fn).toHaveBeenCalledWith('arg1', 'arg2');
    expect(result).toBe('result');
  });

  it('should queue when offline', async () => {
    const fn = jest.fn();
    const queue = createOfflineQueue({ onSync: jest.fn() });
    const onQueued = jest.fn();

    const wrapped = withOfflineQueue(fn, {
      type: 'CREATE_ITEM',
      queue,
      onQueued,
      checkOnline: () => false,
    });

    const result = await wrapped({ data: 'value' });

    expect(fn).not.toHaveBeenCalled();
    expect(onQueued).toHaveBeenCalled();
    expect(typeof result).toBe('string'); // Returns queue ID
    expect(queue.getQueue()).toHaveLength(1);
    expect(queue.getQueue()[0].type).toBe('CREATE_ITEM');
  });
});
