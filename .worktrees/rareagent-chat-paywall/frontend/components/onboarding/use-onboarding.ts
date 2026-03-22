'use client';

import { useState, useEffect, useCallback } from 'react';

const ONBOARDING_KEY = 'issueflow_onboarding_v1';

export interface OnboardingState {
  completed: boolean;
  completedSteps: string[];
  dismissedAt?: string;
  firstSeenAt: string;
}

const DEFAULT_STATE: OnboardingState = {
  completed: false,
  completedSteps: [],
  firstSeenAt: new Date().toISOString(),
};

/**
 * Hook to manage first-run onboarding state via localStorage.
 * Returns the current state, helpers to mark steps done, and dismiss.
 */
export function useOnboarding() {
  const [state, setState] = useState<OnboardingState | null>(null);
  const [isOpen, setIsOpen] = useState(false);

  // Load from localStorage on mount (client only)
  useEffect(() => {
    try {
      const raw = localStorage.getItem(ONBOARDING_KEY);
      if (raw) {
        const parsed: OnboardingState = JSON.parse(raw);
        setState(parsed);
        // Only auto-open if not already completed/dismissed
        if (!parsed.completed && !parsed.dismissedAt) {
          setIsOpen(true);
        }
      } else {
        // First ever visit
        setState(DEFAULT_STATE);
        setIsOpen(true);
      }
    } catch {
      setState(DEFAULT_STATE);
      setIsOpen(true);
    }
  }, []);

  const persistFn = useCallback((next: OnboardingState) => {
    try {
      localStorage.setItem(ONBOARDING_KEY, JSON.stringify(next));
    } catch {
      // storage full or blocked — degrade silently
    }
  }, []);

  const completeStep = useCallback(
    (stepId: string) => {
      setState((prev) => {
        const current = prev ?? DEFAULT_STATE;
        if (current.completedSteps.includes(stepId)) return current;
        const next: OnboardingState = {
          ...current,
          completedSteps: [...current.completedSteps, stepId],
        };
        persistFn(next);
        return next;
      });
    },
    [persistFn]
  );

  const markCompleted = useCallback(() => {
    setState((prev) => {
      const next: OnboardingState = {
        ...(prev ?? DEFAULT_STATE),
        completed: true,
        dismissedAt: new Date().toISOString(),
      };
      persistFn(next);
      return next;
    });
    setIsOpen(false);
  }, [persistFn]);

  const dismiss = useCallback(() => {
    setState((prev) => {
      const next: OnboardingState = {
        ...(prev ?? DEFAULT_STATE),
        dismissedAt: new Date().toISOString(),
      };
      persistFn(next);
      return next;
    });
    setIsOpen(false);
  }, [persistFn]);

  const reopen = useCallback(() => setIsOpen(true), []);

  const reset = useCallback(() => {
    try { localStorage.removeItem(ONBOARDING_KEY); } catch { /* silent */ }
    setState({ ...DEFAULT_STATE, firstSeenAt: new Date().toISOString() });
    setIsOpen(true);
  }, []);

  return {
    state,
    isOpen,
    completeStep,
    markCompleted,
    dismiss,
    reopen,
    reset,
  };
}
