'use client';

import { useState, useEffect, useCallback } from 'react';

/**
 * Network status state
 */
export interface NetworkStatus {
  /** Whether the browser reports being online */
  isOnline: boolean;
  /** Whether we've confirmed connectivity to our API */
  isConnected: boolean;
  /** Time of last successful API connection */
  lastConnectedAt: Date | null;
  /** Time since last connection in milliseconds */
  disconnectedFor: number;
}

/**
 * Network status event listeners
 */
type NetworkStatusListener = (status: NetworkStatus) => void;

/**
 * Global network status manager
 */
class NetworkStatusManager {
  private status: NetworkStatus = {
    isOnline: typeof navigator !== 'undefined' ? navigator.onLine : true,
    isConnected: true,
    lastConnectedAt: null,
    disconnectedFor: 0,
  };

  private listeners: Set<NetworkStatusListener> = new Set();
  private healthCheckInterval: ReturnType<typeof setInterval> | null = null;
  private healthCheckUrl = '/api/health';

  constructor() {
    if (typeof window !== 'undefined') {
      window.addEventListener('online', this.handleOnline);
      window.addEventListener('offline', this.handleOffline);
      this.startHealthCheck();
    }
  }

  private handleOnline = () => {
    this.updateStatus({ isOnline: true });
    // Immediately check connectivity when coming back online
    this.checkConnectivity();
  };

  private handleOffline = () => {
    this.updateStatus({
      isOnline: false,
      isConnected: false,
    });
  };

  private updateStatus(updates: Partial<NetworkStatus>) {
    const wasConnected = this.status.isConnected;
    this.status = { ...this.status, ...updates };

    // Update disconnected time
    if (this.status.isConnected && !wasConnected) {
      this.status.lastConnectedAt = new Date();
      this.status.disconnectedFor = 0;
    } else if (!this.status.isConnected && this.status.lastConnectedAt) {
      this.status.disconnectedFor = Date.now() - this.status.lastConnectedAt.getTime();
    }

    // Notify all listeners
    this.listeners.forEach((listener) => listener(this.status));
  }

  /**
   * Check actual connectivity to our API
   */
  async checkConnectivity(): Promise<boolean> {
    if (!this.status.isOnline) {
      return false;
    }

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 5000);

      const response = await fetch(this.healthCheckUrl, {
        method: 'HEAD',
        signal: controller.signal,
        cache: 'no-store',
      });

      clearTimeout(timeoutId);

      const isConnected = response.ok;
      this.updateStatus({
        isConnected,
        lastConnectedAt: isConnected ? new Date() : this.status.lastConnectedAt,
      });

      return isConnected;
    } catch {
      this.updateStatus({ isConnected: false });
      return false;
    }
  }

  /**
   * Start periodic health checks
   */
  private startHealthCheck() {
    // Check every 30 seconds when online, every 5 seconds when offline
    const runCheck = () => {
      const interval = this.status.isConnected ? 30000 : 5000;

      if (this.healthCheckInterval) {
        clearInterval(this.healthCheckInterval);
      }

      this.healthCheckInterval = setInterval(() => {
        this.checkConnectivity();
      }, interval);
    };

    // Initial check
    this.checkConnectivity().then(() => runCheck());
  }

  /**
   * Subscribe to network status changes
   */
  subscribe(listener: NetworkStatusListener): () => void {
    this.listeners.add(listener);
    // Immediately call with current status
    listener(this.status);

    return () => {
      this.listeners.delete(listener);
    };
  }

  /**
   * Get current network status
   */
  getStatus(): NetworkStatus {
    return { ...this.status };
  }

  /**
   * Force a connectivity check
   */
  forceCheck(): Promise<boolean> {
    return this.checkConnectivity();
  }

  /**
   * Set custom health check URL
   */
  setHealthCheckUrl(url: string) {
    this.healthCheckUrl = url;
  }

  /**
   * Cleanup (for testing)
   */
  destroy() {
    if (typeof window !== 'undefined') {
      window.removeEventListener('online', this.handleOnline);
      window.removeEventListener('offline', this.handleOffline);
    }
    if (this.healthCheckInterval) {
      clearInterval(this.healthCheckInterval);
    }
    this.listeners.clear();
  }
}

// Singleton instance
let networkStatusManager: NetworkStatusManager | null = null;

/**
 * Get the network status manager singleton
 */
export function getNetworkStatusManager(): NetworkStatusManager {
  if (!networkStatusManager) {
    networkStatusManager = new NetworkStatusManager();
  }
  return networkStatusManager;
}

/**
 * React hook for network status
 *
 * @example
 * function MyComponent() {
 *   const { isOnline, isConnected } = useNetworkStatus();
 *
 *   if (!isOnline) {
 *     return <OfflineBanner />;
 *   }
 *
 *   if (!isConnected) {
 *     return <ConnectionIssuesBanner />;
 *   }
 *
 *   return <Content />;
 * }
 */
export function useNetworkStatus(): NetworkStatus & {
  checkConnectivity: () => Promise<boolean>;
} {
  const [status, setStatus] = useState<NetworkStatus>(() => {
    if (typeof window === 'undefined') {
      return {
        isOnline: true,
        isConnected: true,
        lastConnectedAt: null,
        disconnectedFor: 0,
      };
    }
    return getNetworkStatusManager().getStatus();
  });

  useEffect(() => {
    const manager = getNetworkStatusManager();
    return manager.subscribe(setStatus);
  }, []);

  const checkConnectivity = useCallback(() => {
    return getNetworkStatusManager().forceCheck();
  }, []);

  return {
    ...status,
    checkConnectivity,
  };
}

/**
 * Offline banner component props
 */
interface OfflineBannerProps {
  className?: string;
}

/**
 * Simple offline indicator component
 */
export function OfflineBanner({ className }: OfflineBannerProps) {
  const { isOnline, isConnected } = useNetworkStatus();

  if (isOnline && isConnected) {
    return null;
  }

  return (
    <div
      role="alert"
      className={`bg-yellow-50 border-b border-yellow-200 px-4 py-2 text-center text-sm text-yellow-800 ${className || ''}`}
    >
      {!isOnline ? (
        <>
          <strong>You&apos;re offline.</strong> Some features may be unavailable.
        </>
      ) : (
        <>
          <strong>Connection issues.</strong> We&apos;re having trouble reaching our servers.
        </>
      )}
    </div>
  );
}
