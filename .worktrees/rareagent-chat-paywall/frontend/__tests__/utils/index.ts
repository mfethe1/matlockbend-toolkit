/**
 * @fileoverview Test Utilities Index
 *
 * Re-exports all test utilities for convenient imports.
 *
 * @module __tests__/utils
 *
 * @example
 * import {
 *   render,
 *   screen,
 *   createMockUser,
 *   setupFetchMock,
 *   renderHookWithProviders,
 *   server,
 *   FormTester,
 *   expectSnapshotMatch,
 * } from '@/__tests__/utils';
 */

// Mock factories
export * from './mock-factories';

// Test utilities
export * from './test-utils';

// API mocking
export * from './api-mocks';

// Hook testing utilities
export * from './hook-utils';

// MSW handlers and server - disabled by default (requires explicit import with proper setup)
// export * from './msw-handlers';
// export * from './msw-server';

// Snapshot utilities
export * from './snapshot-utils';

// Component testing helpers
export * from './component-helpers';
