'use client';

import React, { createContext, useContext, useEffect, ReactNode } from 'react';
import { errorTracker, type UserContext } from './error-tracking';
import { createSentryReporter } from './sentry-reporter';

let initialized = false;

export interface ObservabilityOptions {
  enableErrorTracking?: boolean;
  enablePerformance?: boolean;
  enableAnalytics?: boolean;
}

export function initializeObservability() {
  if (initialized) return;
  if (typeof window === 'undefined') return;

  const sentryReporter = createSentryReporter();
  if (sentryReporter) {
    errorTracker.addReporter(sentryReporter);
  }

  errorTracker.configure({
    enabled: true,
    environment: process.env.NODE_ENV,
    release: process.env.NEXT_PUBLIC_APP_VERSION,
  });

  initialized = true;
}

export function setUserContext(context: UserContext): void {
  errorTracker.setUser(context);
}

export function clearUserContext(): void {
  errorTracker.setUser(null);
}

interface ObservabilityContextValue {
  initialized: boolean;
  setUser: (context: UserContext) => void;
  clearUser: () => void;
}

const ObservabilityContext = createContext<ObservabilityContextValue>({
  initialized: false,
  setUser: () => {},
  clearUser: () => {},
});

interface ObservabilityProviderProps {
  children: ReactNode;
  options?: ObservabilityOptions;
}

export function ObservabilityProvider({ children, options }: ObservabilityProviderProps) {
  useEffect(() => {
    if (options?.enableErrorTracking !== false) {
      initializeObservability();
    }
  }, [options]);

  const value: ObservabilityContextValue = {
    initialized,
    setUser: setUserContext,
    clearUser: clearUserContext,
  };

  return (
    <ObservabilityContext.Provider value={value}>
      {children}
    </ObservabilityContext.Provider>
  );
}

export function useObservability(): ObservabilityContextValue {
  return useContext(ObservabilityContext);
}

export function withObservability<P extends object>(
  Component: React.ComponentType<P>,
  options?: ObservabilityOptions
): React.FC<P> {
  const WrappedComponent: React.FC<P> = (props) => (
    <ObservabilityProvider options={options}>
      <Component {...props} />
    </ObservabilityProvider>
  );
  WrappedComponent.displayName = `withObservability(${Component.displayName || Component.name || 'Component'})`;
  return WrappedComponent;
}
