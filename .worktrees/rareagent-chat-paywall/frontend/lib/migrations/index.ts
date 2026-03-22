/**
 * @fileoverview Data Migration Utilities
 *
 * Provides utilities for migrating data schemas between versions.
 * Essential for maintaining backwards compatibility during updates.
 *
 * @module lib/migrations
 *
 * @example
 * // Define migrations
 * const userMigrations = createMigrationRunner<User>('user-settings', [
 *   {
 *     version: 1,
 *     up: (data) => ({ ...data, newField: 'default' }),
 *   },
 *   {
 *     version: 2,
 *     up: (data) => ({ ...data, renamedField: data.oldField }),
 *   },
 * ]);
 *
 * // Migrate data
 * const migratedUser = userMigrations.migrate(storedUser, storedVersion);
 */

/**
 * Definition of a single migration step.
 */
export interface Migration<T> {
  /** Version number this migration upgrades to */
  version: number;
  /** Function to upgrade data from previous version */
  up: (data: T) => T;
  /** Optional function to downgrade (rollback) */
  down?: (data: T) => T;
  /** Description of what this migration does */
  description?: string;
}

/**
 * Result of a migration operation.
 */
export interface MigrationResult<T> {
  /** The migrated data */
  data: T;
  /** The version after migration */
  version: number;
  /** Whether any migrations were applied */
  migrated: boolean;
  /** List of migrations that were applied */
  appliedMigrations: number[];
}

/**
 * Options for migration runner.
 */
export interface MigrationOptions {
  /** Whether to log migration steps (default: development only) */
  verbose?: boolean;
  /** Custom logger function */
  logger?: (message: string) => void;
  /** Whether to throw on migration errors (default: true) */
  throwOnError?: boolean;
}

/**
 * Creates a migration runner for a specific data type.
 *
 * @param key - Unique identifier for this migration set
 * @param migrations - Array of migrations sorted by version
 * @param options - Migration options
 * @returns Migration runner with migrate and rollback methods
 *
 * @example
 * const settingsMigrations = createMigrationRunner('app-settings', [
 *   {
 *     version: 1,
 *     up: (data) => ({ ...data, theme: data.theme ?? 'light' }),
 *     description: 'Add default theme',
 *   },
 *   {
 *     version: 2,
 *     up: (data) => ({
 *       ...data,
 *       notifications: { email: true, push: data.pushEnabled ?? false },
 *     }),
 *     down: (data) => ({
 *       ...data,
 *       pushEnabled: data.notifications?.push,
 *     }),
 *     description: 'Restructure notification settings',
 *   },
 * ]);
 *
 * // Migrate from version 0 to latest
 * const result = settingsMigrations.migrate(oldSettings, 0);
 */
export function createMigrationRunner<T>(
  key: string,
  migrations: Migration<T>[],
  options: MigrationOptions = {}
): {
  migrate: (data: T, fromVersion: number, toVersion?: number) => MigrationResult<T>;
  rollback: (data: T, fromVersion: number, toVersion: number) => MigrationResult<T>;
  getCurrentVersion: () => number;
  getMigrations: () => Migration<T>[];
  validateData: (data: unknown) => data is T;
} {
  const {
    verbose = process.env.NODE_ENV === 'development',
    logger = console.log,
    throwOnError = true,
  } = options;

  // Sort migrations by version
  const sortedMigrations = [...migrations].sort((a, b) => a.version - b.version);

  // Get current (latest) version
  const currentVersion =
    sortedMigrations.length > 0
      ? sortedMigrations[sortedMigrations.length - 1].version
      : 0;

  const log = (message: string) => {
    if (verbose) {
      logger(`[Migration:${key}] ${message}`);
    }
  };

  return {
    /**
     * Migrate data from one version to another (or latest).
     */
    migrate: (data: T, fromVersion: number, toVersion?: number): MigrationResult<T> => {
      const targetVersion = toVersion ?? currentVersion;
      const appliedMigrations: number[] = [];

      if (fromVersion >= targetVersion) {
        return {
          data,
          version: fromVersion,
          migrated: false,
          appliedMigrations: [],
        };
      }

      log(`Migrating from v${fromVersion} to v${targetVersion}`);

      let migratedData = data;
      let currentDataVersion = fromVersion;

      for (const migration of sortedMigrations) {
        if (migration.version <= fromVersion) continue;
        if (migration.version > targetVersion) break;

        try {
          log(`Applying migration v${migration.version}: ${migration.description ?? 'No description'}`);
          migratedData = migration.up(migratedData);
          currentDataVersion = migration.version;
          appliedMigrations.push(migration.version);
        } catch (error) {
          const errorMessage = `Migration v${migration.version} failed: ${error instanceof Error ? error.message : String(error)}`;
          log(errorMessage);

          if (throwOnError) {
            throw new MigrationError(key, migration.version, error);
          }

          // Return data at last successful version
          return {
            data: migratedData,
            version: currentDataVersion,
            migrated: appliedMigrations.length > 0,
            appliedMigrations,
          };
        }
      }

      log(`Migration complete. Applied ${appliedMigrations.length} migrations.`);

      return {
        data: migratedData,
        version: currentDataVersion,
        migrated: appliedMigrations.length > 0,
        appliedMigrations,
      };
    },

    /**
     * Rollback data from one version to an earlier version.
     * Requires down() functions to be defined on migrations.
     */
    rollback: (data: T, fromVersion: number, toVersion: number): MigrationResult<T> => {
      if (toVersion >= fromVersion) {
        return {
          data,
          version: fromVersion,
          migrated: false,
          appliedMigrations: [],
        };
      }

      log(`Rolling back from v${fromVersion} to v${toVersion}`);

      const appliedMigrations: number[] = [];
      let rolledBackData = data;
      let currentDataVersion = fromVersion;

      // Rollback in reverse order
      const reverseMigrations = [...sortedMigrations].reverse();

      for (const migration of reverseMigrations) {
        if (migration.version > fromVersion) continue;
        if (migration.version <= toVersion) break;

        if (!migration.down) {
          throw new MigrationError(
            key,
            migration.version,
            new Error(`No rollback (down) function defined for version ${migration.version}`)
          );
        }

        try {
          log(`Rolling back v${migration.version}`);
          rolledBackData = migration.down(rolledBackData);
          currentDataVersion = migration.version - 1;
          appliedMigrations.push(migration.version);
        } catch (error) {
          if (throwOnError) {
            throw new MigrationError(key, migration.version, error);
          }

          return {
            data: rolledBackData,
            version: currentDataVersion,
            migrated: appliedMigrations.length > 0,
            appliedMigrations,
          };
        }
      }

      return {
        data: rolledBackData,
        version: currentDataVersion,
        migrated: appliedMigrations.length > 0,
        appliedMigrations,
      };
    },

    /**
     * Get the current (latest) schema version.
     */
    getCurrentVersion: () => currentVersion,

    /**
     * Get all registered migrations.
     */
    getMigrations: () => [...sortedMigrations],

    /**
     * Validate that data matches the expected type.
     * Override this with actual validation in production.
     */
    validateData: (data: unknown): data is T => {
      return data !== null && typeof data === 'object';
    },
  };
}

/**
 * Error thrown when a migration fails.
 */
export class MigrationError extends Error {
  constructor(
    public readonly key: string,
    public readonly version: number,
    public readonly cause: unknown
  ) {
    super(
      `Migration failed for '${key}' at version ${version}: ${
        cause instanceof Error ? cause.message : String(cause)
      }`
    );
    this.name = 'MigrationError';
  }
}

/**
 * Utility to migrate localStorage data with version tracking.
 *
 * @param key - localStorage key
 * @param migrations - Array of migrations
 * @param defaultValue - Default value if nothing stored
 * @returns Object with get, set, and clear methods
 *
 * @example
 * const settingsStorage = createVersionedStorage('user-settings', [
 *   { version: 1, up: (data) => ({ ...data, newField: true }) },
 * ], { theme: 'light' });
 *
 * // Get data (automatically migrates if needed)
 * const settings = settingsStorage.get();
 *
 * // Update data
 * settingsStorage.set({ ...settings, theme: 'dark' });
 */
export function createVersionedStorage<T>(
  key: string,
  migrations: Migration<T>[],
  defaultValue: T
): {
  get: () => T;
  set: (value: T) => void;
  clear: () => void;
  getVersion: () => number;
} {
  const versionKey = `${key}__version`;
  const runner = createMigrationRunner<T>(key, migrations);

  return {
    get: (): T => {
      if (typeof window === 'undefined') {
        return defaultValue;
      }

      try {
        const stored = localStorage.getItem(key);
        if (!stored) {
          return defaultValue;
        }

        const storedVersion = parseInt(localStorage.getItem(versionKey) ?? '0', 10);
        const data = JSON.parse(stored) as T;

        // Migrate if needed
        const result = runner.migrate(data, storedVersion);

        if (result.migrated) {
          // Persist migrated data
          localStorage.setItem(key, JSON.stringify(result.data));
          localStorage.setItem(versionKey, result.version.toString());
        }

        return result.data;
      } catch {
        return defaultValue;
      }
    },

    set: (value: T): void => {
      if (typeof window === 'undefined') return;

      localStorage.setItem(key, JSON.stringify(value));
      localStorage.setItem(versionKey, runner.getCurrentVersion().toString());
    },

    clear: (): void => {
      if (typeof window === 'undefined') return;

      localStorage.removeItem(key);
      localStorage.removeItem(versionKey);
    },

    getVersion: (): number => {
      if (typeof window === 'undefined') return 0;

      return parseInt(localStorage.getItem(versionKey) ?? '0', 10);
    },
  };
}

/**
 * Helper to compose multiple migration functions.
 *
 * @example
 * const migration = {
 *   version: 2,
 *   up: composeMigrations(
 *     addField('newField', 'default'),
 *     renameField('oldName', 'newName'),
 *     removeField('deprecatedField'),
 *   ),
 * };
 */
export function composeMigrations<T>(
  ...fns: Array<(data: T) => T>
): (data: T) => T {
  return (data: T) => fns.reduce((acc, fn) => fn(acc), data);
}

/**
 * Helper to add a field with default value.
 */
export function addField<T extends object, K extends string, V>(
  field: K,
  defaultValue: V
): (data: T) => T & Record<K, V> {
  return (data: T) => ({
    ...data,
    [field]: defaultValue,
  } as T & Record<K, V>);
}

/**
 * Helper to rename a field.
 */
export function renameField<T extends object>(
  oldName: string,
  newName: string
): (data: T) => T {
  return (data: T) => {
    const { [oldName as keyof T]: value, ...rest } = data;
    return {
      ...rest,
      [newName]: value,
    } as T;
  };
}

/**
 * Helper to remove a field.
 */
export function removeField<T extends object>(field: string): (data: T) => T {
  return (data: T) => {
    const { [field as keyof T]: _, ...rest } = data;
    return rest as T;
  };
}

/**
 * Helper to transform a field value.
 */
export function transformField<T extends object, K extends keyof T>(
  field: K,
  transform: (value: T[K]) => T[K]
): (data: T) => T {
  return (data: T) => ({
    ...data,
    [field]: transform(data[field]),
  });
}
