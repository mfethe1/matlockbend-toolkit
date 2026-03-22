/**
 * @fileoverview Tests for data migration utilities
 */

import {
  createMigrationRunner,
  createVersionedStorage,
  composeMigrations,
  addField,
  renameField,
  removeField,
  transformField,
  MigrationError,
} from '@/lib/migrations';

describe('createMigrationRunner', () => {
  interface TestData {
    name: string;
    count?: number;
    newField?: string;
    renamedField?: string;
  }

  const migrations = [
    {
      version: 1,
      up: (data: TestData) => ({ ...data, count: data.count ?? 0 }),
      down: (data: TestData) => {
        const { count: _, ...rest } = data;
        return rest as TestData;
      },
      description: 'Add count field',
    },
    {
      version: 2,
      up: (data: TestData) => ({ ...data, newField: 'default' }),
      down: (data: TestData) => {
        const { newField: _, ...rest } = data;
        return rest as TestData;
      },
      description: 'Add newField',
    },
    {
      version: 3,
      up: (data: TestData) => ({
        ...data,
        renamedField: data.name,
      }),
      down: (data: TestData) => {
        const { renamedField: _, ...rest } = data;
        return rest as TestData;
      },
      description: 'Add renamedField',
    },
  ];

  const runner = createMigrationRunner<TestData>('test-data', migrations, {
    verbose: false,
  });

  describe('migrate', () => {
    it('should migrate from version 0 to latest', () => {
      const data = { name: 'Test' };
      const result = runner.migrate(data, 0);

      expect(result.version).toBe(3);
      expect(result.migrated).toBe(true);
      expect(result.appliedMigrations).toEqual([1, 2, 3]);
      expect(result.data).toEqual({
        name: 'Test',
        count: 0,
        newField: 'default',
        renamedField: 'Test',
      });
    });

    it('should migrate to specific version', () => {
      const data = { name: 'Test' };
      const result = runner.migrate(data, 0, 2);

      expect(result.version).toBe(2);
      expect(result.appliedMigrations).toEqual([1, 2]);
      expect(result.data.count).toBe(0);
      expect(result.data.newField).toBe('default');
      expect(result.data.renamedField).toBeUndefined();
    });

    it('should not migrate if already at target version', () => {
      const data = { name: 'Test', count: 5, newField: 'custom' };
      const result = runner.migrate(data, 2, 2);

      expect(result.migrated).toBe(false);
      expect(result.appliedMigrations).toEqual([]);
      expect(result.data).toEqual(data);
    });

    it('should not migrate if version is higher than target', () => {
      const data = { name: 'Test' };
      const result = runner.migrate(data, 5, 3);

      expect(result.migrated).toBe(false);
      expect(result.version).toBe(5);
    });

    it('should preserve existing data during migration', () => {
      const data = { name: 'Custom Name', count: 42 };
      const result = runner.migrate(data, 1);

      expect(result.data.name).toBe('Custom Name');
      expect(result.data.count).toBe(42);
    });
  });

  describe('rollback', () => {
    it('should rollback to previous version', () => {
      const data = {
        name: 'Test',
        count: 0,
        newField: 'default',
        renamedField: 'Test',
      };
      const result = runner.rollback(data, 3, 1);

      expect(result.version).toBe(1);
      expect(result.migrated).toBe(true);
      expect(result.appliedMigrations).toEqual([3, 2]);
      expect(result.data.newField).toBeUndefined();
      expect(result.data.renamedField).toBeUndefined();
    });

    it('should not rollback if target is higher than current', () => {
      const data = { name: 'Test', count: 0 };
      const result = runner.rollback(data, 1, 2);

      expect(result.migrated).toBe(false);
      expect(result.version).toBe(1);
    });
  });

  describe('getCurrentVersion', () => {
    it('should return the latest version', () => {
      expect(runner.getCurrentVersion()).toBe(3);
    });

    it('should return 0 for empty migrations', () => {
      const emptyRunner = createMigrationRunner('empty', []);
      expect(emptyRunner.getCurrentVersion()).toBe(0);
    });
  });

  describe('getMigrations', () => {
    it('should return all migrations', () => {
      const migs = runner.getMigrations();
      expect(migs).toHaveLength(3);
      expect(migs[0].version).toBe(1);
      expect(migs[2].version).toBe(3);
    });
  });

  describe('error handling', () => {
    it('should throw MigrationError on failure', () => {
      const failingMigrations = [
        {
          version: 1,
          up: () => {
            throw new Error('Migration failed');
          },
        },
      ];

      const failingRunner = createMigrationRunner('failing', failingMigrations, {
        verbose: false,
      });

      expect(() => failingRunner.migrate({ name: 'test' }, 0)).toThrow(MigrationError);
    });

    it('should not throw when throwOnError is false', () => {
      const failingMigrations = [
        {
          version: 1,
          up: (data: TestData) => ({ ...data, count: 0 }),
        },
        {
          version: 2,
          up: () => {
            throw new Error('V2 failed');
          },
        },
      ];

      const runner = createMigrationRunner<TestData>('partial', failingMigrations, {
        verbose: false,
        throwOnError: false,
      });

      const result = runner.migrate({ name: 'test' }, 0);

      // Should stop at version 1 (before failure)
      expect(result.version).toBe(1);
      expect(result.appliedMigrations).toEqual([1]);
    });
  });
});

describe('createVersionedStorage', () => {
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

  it('should return default value when nothing stored', () => {
    const storage = createVersionedStorage(
      'test-storage',
      [],
      { theme: 'light' }
    );

    expect(storage.get()).toEqual({ theme: 'light' });
  });

  it('should persist and retrieve data', () => {
    const storage = createVersionedStorage(
      'persist-test',
      [],
      { count: 0 }
    );

    storage.set({ count: 42 });
    expect(storage.get()).toEqual({ count: 42 });
  });

  it('should migrate stored data on read', () => {
    interface Settings {
      theme: string;
      newSetting?: string;
    }

    // Store old version data
    localStorage.setItem('migrate-storage', JSON.stringify({ theme: 'dark' }));
    localStorage.setItem('migrate-storage__version', '0');

    const storage = createVersionedStorage<Settings>(
      'migrate-storage',
      [
        {
          version: 1,
          up: (data) => ({ ...data, newSetting: 'default' }),
        },
      ],
      { theme: 'light' }
    );

    const result = storage.get();

    expect(result.theme).toBe('dark');
    expect(result.newSetting).toBe('default');
    expect(storage.getVersion()).toBe(1);
  });

  it('should clear data', () => {
    const storage = createVersionedStorage(
      'clear-test',
      [],
      { value: 'default' }
    );

    storage.set({ value: 'custom' });
    expect(storage.get()).toEqual({ value: 'custom' });

    storage.clear();
    expect(storage.get()).toEqual({ value: 'default' });
  });

  it('should track version', () => {
    const storage = createVersionedStorage(
      'version-track',
      [
        { version: 1, up: (d: object) => d },
        { version: 2, up: (d: object) => d },
      ],
      {}
    );

    storage.set({ data: 'test' });
    expect(storage.getVersion()).toBe(2);
  });
});

describe('migration helpers', () => {
  describe('composeMigrations', () => {
    it('should compose multiple functions', () => {
      interface Data {
        a: number;
        b?: number;
        c?: number;
      }

      const composed = composeMigrations<Data>(
        (data) => ({ ...data, b: data.a * 2 }),
        (data) => ({ ...data, c: (data.b ?? 0) + 1 })
      );

      const result = composed({ a: 5 });

      expect(result).toEqual({ a: 5, b: 10, c: 11 });
    });
  });

  describe('addField', () => {
    it('should add field with default value', () => {
      const migration = addField('newField', 'default');
      const result = migration({ existing: 'value' });

      expect(result).toEqual({
        existing: 'value',
        newField: 'default',
      });
    });
  });

  describe('renameField', () => {
    it('should rename field', () => {
      const migration = renameField('oldName', 'newName');
      const result = migration({ oldName: 'value', other: 'data' });

      expect(result).toEqual({
        newName: 'value',
        other: 'data',
      });
      expect(result).not.toHaveProperty('oldName');
    });
  });

  describe('removeField', () => {
    it('should remove field', () => {
      const migration = removeField('toRemove');
      const result = migration({ toRemove: 'gone', keep: 'stay' });

      expect(result).toEqual({ keep: 'stay' });
      expect(result).not.toHaveProperty('toRemove');
    });
  });

  describe('transformField', () => {
    it('should transform field value', () => {
      interface Data {
        count: number;
      }

      const migration = transformField<Data, 'count'>('count', (v) => v * 2);
      const result = migration({ count: 5 });

      expect(result).toEqual({ count: 10 });
    });
  });
});

describe('MigrationError', () => {
  it('should include key and version in message', () => {
    const error = new MigrationError('test-key', 2, new Error('Inner error'));

    expect(error.name).toBe('MigrationError');
    expect(error.key).toBe('test-key');
    expect(error.version).toBe(2);
    expect(error.message).toContain('test-key');
    expect(error.message).toContain('2');
    expect(error.message).toContain('Inner error');
  });

  it('should handle non-Error cause', () => {
    const error = new MigrationError('key', 1, 'string error');

    expect(error.message).toContain('string error');
    expect(error.cause).toBe('string error');
  });
});
