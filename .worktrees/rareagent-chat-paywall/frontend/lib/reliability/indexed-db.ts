/**
 * @fileoverview IndexedDB Storage Utilities
 *
 * Provides a typed wrapper around IndexedDB for reliable offline data storage.
 * Supports versioning, migrations, and automatic serialization.
 *
 * @module lib/reliability/indexed-db
 *
 * @example
 * const db = createIndexedDB({
 *   name: 'my-app',
 *   version: 1,
 *   stores: {
 *     tickets: { keyPath: 'id', indexes: ['status', 'assignee'] },
 *     drafts: { keyPath: 'id', autoIncrement: true },
 *   },
 * });
 *
 * // Store data
 * await db.put('tickets', ticket);
 *
 * // Retrieve data
 * const ticket = await db.get('tickets', ticketId);
 */

import * as React from 'react';

// =============================================================================
// Types
// =============================================================================

/**
 * Index configuration
 */
export interface IndexConfig {
  /** Key path for the index */
  keyPath: string | string[];
  /** Whether the index values must be unique */
  unique?: boolean;
  /** Whether the index is on an array property */
  multiEntry?: boolean;
}

/**
 * Object store configuration
 */
export interface StoreConfig {
  /** Primary key path */
  keyPath?: string | string[];
  /** Whether to auto-increment the key */
  autoIncrement?: boolean;
  /** Index configurations */
  indexes?: Record<string, IndexConfig | string>;
}

/**
 * Database configuration
 */
export interface IndexedDBConfig {
  /** Database name */
  name: string;
  /** Database version (increment to trigger migration) */
  version: number;
  /** Object store configurations */
  stores: Record<string, StoreConfig>;
  /** Migration handler */
  onUpgrade?: (
    db: IDBDatabase,
    oldVersion: number,
    newVersion: number,
    transaction: IDBTransaction
  ) => void;
}

/**
 * Query options for getAll
 */
export interface QueryOptions {
  /** Index to query on */
  index?: string;
  /** Range for the query */
  range?: IDBKeyRange | IDBValidKey;
  /** Maximum number of results */
  limit?: number;
  /** Direction of iteration */
  direction?: IDBCursorDirection;
}

// =============================================================================
// IndexedDB Wrapper
// =============================================================================

/**
 * Create an IndexedDB wrapper with typed operations
 *
 * @example
 * const db = createIndexedDB({
 *   name: 'jiraflow',
 *   version: 1,
 *   stores: {
 *     tickets: {
 *       keyPath: 'id',
 *       indexes: {
 *         status: 'status',
 *         assignee: { keyPath: 'assigneeId', unique: false },
 *         created: { keyPath: 'createdAt', unique: false },
 *       },
 *     },
 *     cache: {
 *       keyPath: 'key',
 *       indexes: { expires: 'expiresAt' },
 *     },
 *   },
 * });
 *
 * // CRUD operations
 * await db.put('tickets', ticket);
 * const ticket = await db.get('tickets', 'TICKET-123');
 * const openTickets = await db.getByIndex('tickets', 'status', 'open');
 * await db.delete('tickets', 'TICKET-123');
 */
export function createIndexedDB(config: IndexedDBConfig): {
  /** Get a single item by key */
  get: <T>(storeName: string, key: IDBValidKey) => Promise<T | undefined>;
  /** Get all items, optionally filtered */
  getAll: <T>(storeName: string, options?: QueryOptions) => Promise<T[]>;
  /** Get items by index value */
  getByIndex: <T>(
    storeName: string,
    indexName: string,
    value: IDBValidKey
  ) => Promise<T[]>;
  /** Put (insert/update) an item */
  put: <T>(storeName: string, item: T, key?: IDBValidKey) => Promise<IDBValidKey>;
  /** Put multiple items */
  putAll: <T>(storeName: string, items: T[]) => Promise<void>;
  /** Delete an item by key */
  delete: (storeName: string, key: IDBValidKey) => Promise<void>;
  /** Delete multiple items by keys */
  deleteAll: (storeName: string, keys: IDBValidKey[]) => Promise<void>;
  /** Clear all items in a store */
  clear: (storeName: string) => Promise<void>;
  /** Count items in a store */
  count: (storeName: string, query?: IDBValidKey | IDBKeyRange) => Promise<number>;
  /** Check if a key exists */
  has: (storeName: string, key: IDBValidKey) => Promise<boolean>;
  /** Get all keys in a store */
  keys: (storeName: string) => Promise<IDBValidKey[]>;
  /** Execute a transaction with multiple operations */
  transaction: <T>(
    storeNames: string | string[],
    mode: IDBTransactionMode,
    callback: (stores: Record<string, IDBObjectStore>) => Promise<T>
  ) => Promise<T>;
  /** Close the database connection */
  close: () => void;
  /** Delete the entire database */
  destroy: () => Promise<void>;
} {
  const { name, version, stores, onUpgrade } = config;

  let db: IDBDatabase | null = null;
  let dbPromise: Promise<IDBDatabase> | null = null;

  const getDB = (): Promise<IDBDatabase> => {
    if (db) return Promise.resolve(db);
    if (dbPromise) return dbPromise;

    dbPromise = new Promise((resolve, reject) => {
      const request = indexedDB.open(name, version);

      request.onerror = () => {
        reject(new Error(`Failed to open database: ${request.error?.message}`));
      };

      request.onsuccess = () => {
        db = request.result;
        resolve(db);
      };

      request.onupgradeneeded = (event) => {
        const database = request.result;
        const transaction = request.transaction!;
        const oldVersion = event.oldVersion;

        // Create/update stores
        for (const [storeName, storeConfig] of Object.entries(stores)) {
          let store: IDBObjectStore;

          if (!database.objectStoreNames.contains(storeName)) {
            store = database.createObjectStore(storeName, {
              keyPath: storeConfig.keyPath,
              autoIncrement: storeConfig.autoIncrement,
            });
          } else {
            store = transaction.objectStore(storeName);
          }

          // Create indexes
          if (storeConfig.indexes) {
            for (const [indexName, indexConfig] of Object.entries(
              storeConfig.indexes
            )) {
              if (!store.indexNames.contains(indexName)) {
                if (typeof indexConfig === "string") {
                  store.createIndex(indexName, indexConfig);
                } else {
                  store.createIndex(indexName, indexConfig.keyPath, {
                    unique: indexConfig.unique,
                    multiEntry: indexConfig.multiEntry,
                  });
                }
              }
            }
          }
        }

        // Custom upgrade handler
        onUpgrade?.(database, oldVersion, version, transaction);
      };
    });

    return dbPromise;
  };

  const get = async <T>(
    storeName: string,
    key: IDBValidKey
  ): Promise<T | undefined> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const request = store.get(key);

      request.onsuccess = () => resolve(request.result as T | undefined);
      request.onerror = () => reject(request.error);
    });
  };

  const getAll = async <T>(
    storeName: string,
    options?: QueryOptions
  ): Promise<T[]> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const source = options?.index ? store.index(options.index) : store;

      if (options?.limit || options?.direction) {
        // Use cursor for advanced queries
        const results: T[] = [];
        const request = source.openCursor(
          options.range,
          options.direction ?? "next"
        );

        request.onsuccess = () => {
          const cursor = request.result;
          if (cursor && (!options.limit || results.length < options.limit)) {
            results.push(cursor.value as T);
            cursor.continue();
          } else {
            resolve(results);
          }
        };

        request.onerror = () => reject(request.error);
      } else {
        // Simple getAll
        const request = source.getAll(options?.range);
        request.onsuccess = () => resolve(request.result as T[]);
        request.onerror = () => reject(request.error);
      }
    });
  };

  const getByIndex = async <T>(
    storeName: string,
    indexName: string,
    value: IDBValidKey
  ): Promise<T[]> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const index = store.index(indexName);
      const request = index.getAll(value);

      request.onsuccess = () => resolve(request.result as T[]);
      request.onerror = () => reject(request.error);
    });
  };

  const put = async <T>(
    storeName: string,
    item: T,
    key?: IDBValidKey
  ): Promise<IDBValidKey> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);
      const request = key !== undefined ? store.put(item, key) : store.put(item);

      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  };

  const putAll = async <T>(storeName: string, items: T[]): Promise<void> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);

      transaction.oncomplete = () => resolve();
      transaction.onerror = () => reject(transaction.error);

      for (const item of items) {
        store.put(item);
      }
    });
  };

  const deleteItem = async (
    storeName: string,
    key: IDBValidKey
  ): Promise<void> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);
      const request = store.delete(key);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  };

  const deleteAllItems = async (
    storeName: string,
    keys: IDBValidKey[]
  ): Promise<void> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);

      transaction.oncomplete = () => resolve();
      transaction.onerror = () => reject(transaction.error);

      for (const key of keys) {
        store.delete(key);
      }
    });
  };

  const clear = async (storeName: string): Promise<void> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);
      const request = store.clear();

      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  };

  const count = async (
    storeName: string,
    query?: IDBValidKey | IDBKeyRange
  ): Promise<number> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const request = store.count(query);

      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  };

  const has = async (storeName: string, key: IDBValidKey): Promise<boolean> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const request = store.getKey(key);

      request.onsuccess = () => resolve(request.result !== undefined);
      request.onerror = () => reject(request.error);
    });
  };

  const keys = async (storeName: string): Promise<IDBValidKey[]> => {
    const database = await getDB();

    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const request = store.getAllKeys();

      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  };

  const transaction = async <T>(
    storeNames: string | string[],
    mode: IDBTransactionMode,
    callback: (stores: Record<string, IDBObjectStore>) => Promise<T>
  ): Promise<T> => {
    const database = await getDB();
    const names = Array.isArray(storeNames) ? storeNames : [storeNames];
    const tx = database.transaction(names, mode);

    const stores: Record<string, IDBObjectStore> = {};
    for (const storeName of names) {
      stores[storeName] = tx.objectStore(storeName);
    }

    return callback(stores);
  };

  const close = (): void => {
    if (db) {
      db.close();
      db = null;
      dbPromise = null;
    }
  };

  const destroy = async (): Promise<void> => {
    close();

    return new Promise((resolve, reject) => {
      const request = indexedDB.deleteDatabase(name);
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  };

  return {
    get,
    getAll,
    getByIndex,
    put,
    putAll,
    delete: deleteItem,
    deleteAll: deleteAllItems,
    clear,
    count,
    has,
    keys,
    transaction,
    close,
    destroy,
  };
}

// =============================================================================
// Cache Store
// =============================================================================

interface CacheEntry<T> {
  key: string;
  data: T;
  expiresAt: number;
  createdAt: number;
  tags?: string[];
}

/**
 * Create a cache store backed by IndexedDB
 *
 * @example
 * const cache = createCacheStore('my-app-cache');
 *
 * // Store with expiration
 * await cache.set('user:123', userData, { ttl: 3600000 });
 *
 * // Retrieve
 * const user = await cache.get('user:123');
 *
 * // Invalidate by tag
 * await cache.invalidateByTag('user');
 */
export function createCacheStore<T = unknown>(storeName: string): {
  /** Get cached data */
  get: (key: string) => Promise<T | null>;
  /** Set cached data */
  set: (key: string, data: T, options?: { ttl?: number; tags?: string[] }) => Promise<void>;
  /** Delete cached data */
  delete: (key: string) => Promise<void>;
  /** Check if key exists and is valid */
  has: (key: string) => Promise<boolean>;
  /** Invalidate by tag */
  invalidateByTag: (tag: string) => Promise<void>;
  /** Clear expired entries */
  clearExpired: () => Promise<number>;
  /** Clear all entries */
  clear: () => Promise<void>;
} {
  const db = createIndexedDB({
    name: storeName,
    version: 1,
    stores: {
      cache: {
        keyPath: "key",
        indexes: {
          expiresAt: "expiresAt",
          tags: { keyPath: "tags", multiEntry: true },
        },
      },
    },
  });

  const get = async (key: string): Promise<T | null> => {
    const entry = await db.get<CacheEntry<T>>("cache", key);

    if (!entry) return null;
    if (entry.expiresAt > 0 && Date.now() > entry.expiresAt) {
      await db.delete("cache", key);
      return null;
    }

    return entry.data;
  };

  const set = async (
    key: string,
    data: T,
    options?: { ttl?: number; tags?: string[] }
  ): Promise<void> => {
    const entry: CacheEntry<T> = {
      key,
      data,
      expiresAt: options?.ttl ? Date.now() + options.ttl : 0,
      createdAt: Date.now(),
      tags: options?.tags,
    };

    await db.put("cache", entry);
  };

  const deleteEntry = async (key: string): Promise<void> => {
    await db.delete("cache", key);
  };

  const has = async (key: string): Promise<boolean> => {
    const entry = await db.get<CacheEntry<T>>("cache", key);

    if (!entry) return false;
    if (entry.expiresAt > 0 && Date.now() > entry.expiresAt) {
      await db.delete("cache", key);
      return false;
    }

    return true;
  };

  const invalidateByTag = async (tag: string): Promise<void> => {
    const entries = await db.getByIndex<CacheEntry<T>>("cache", "tags", tag);
    const keys = entries.map((e) => e.key);
    await db.deleteAll("cache", keys);
  };

  const clearExpired = async (): Promise<number> => {
    const now = Date.now();
    const entries = await db.getAll<CacheEntry<T>>("cache", {
      index: "expiresAt",
      range: IDBKeyRange.bound(1, now),
    });

    const keys = entries.map((e) => e.key);
    await db.deleteAll("cache", keys);

    return keys.length;
  };

  const clear = async (): Promise<void> => {
    await db.clear("cache");
  };

  return {
    get,
    set,
    delete: deleteEntry,
    has,
    invalidateByTag,
    clearExpired,
    clear,
  };
}

// =============================================================================
// React Hooks
// =============================================================================

/**
 * Hook to use IndexedDB store
 *
 * @example
 * function TicketList() {
 *   const { data, isLoading, put, remove } = useIndexedDB<Ticket>({
 *     dbName: 'jiraflow',
 *     storeName: 'tickets',
 *   });
 *
 *   return <TicketTable tickets={data} />;
 * }
 */
export function useIndexedDB<T>(config: {
  dbName: string;
  storeName: string;
  storeConfig: StoreConfig;
  autoLoad?: boolean;
}) {
  const { dbName, storeName, storeConfig, autoLoad = true } = config;

  const [data, setData] = React.useState<T[]>([]);
  const [isLoading, setIsLoading] = React.useState(autoLoad);
  const [error, setError] = React.useState<Error | null>(null);

  const dbRef = React.useRef(
    createIndexedDB({
      name: dbName,
      version: 1,
      stores: { [storeName]: storeConfig },
    })
  );

  const load = React.useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const items = await dbRef.current.getAll<T>(storeName);
      setData(items);
    } catch (err) {
      setError(err instanceof Error ? err : new Error(String(err)));
    } finally {
      setIsLoading(false);
    }
  }, [storeName]);

  const put = React.useCallback(
    async (item: T) => {
      await dbRef.current.put(storeName, item);
      await load();
    },
    [storeName, load]
  );

  const remove = React.useCallback(
    async (key: IDBValidKey) => {
      await dbRef.current.delete(storeName, key);
      await load();
    },
    [storeName, load]
  );

  const clear = React.useCallback(async () => {
    await dbRef.current.clear(storeName);
    setData([]);
  }, [storeName]);

  React.useEffect(() => {
    if (autoLoad) {
      load();
    }
  }, [autoLoad, load]);

  return {
    data,
    isLoading,
    error,
    load,
    put,
    remove,
    clear,
    db: dbRef.current,
  };
}
