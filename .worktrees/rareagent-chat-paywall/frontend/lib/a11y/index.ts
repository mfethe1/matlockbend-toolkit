/**
 * @fileoverview Accessibility Utilities
 *
 * Provides utilities for building accessible applications including
 * focus management, screen reader announcements, and more.
 *
 * @module lib/a11y
 *
 * @example
 * import {
 *   useFocusTrap,
 *   useAnnouncer,
 *   announce,
 *   focusSkipTarget,
 * } from '@/lib/a11y';
 */

// Focus management
export {
  // Functions
  getFocusableElements,
  getFirstFocusable,
  getLastFocusable,
  focusSkipTarget,
  // Hooks
  useFocusTrap,
  useFocusReturn,
  useFocusOnMount,
  useRovingTabIndex,
  useKeyboardNavigation,
  // Types
  type FocusTrapOptions,
  type FocusTrapResult,
} from './focus-management';

// Announcements
export {
  // Functions
  announce,
  announceError,
  announceSuccess,
  clearAnnouncements,
  // Hooks
  useAnnouncer,
  useLoadingAnnouncement,
  useListCountAnnouncement,
  useFormErrorAnnouncement,
  useLiveRegion,
  useDebouncedAnnounce,
  useAnnouncerContext,
  // Components
  AnnouncerProvider,
  // Types
  type Politeness,
  type AnnounceOptions,
} from './announcements';
