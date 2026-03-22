'use client';

/**
 * @fileoverview Alerting System
 *
 * Threshold-based alerting for monitoring application health and performance.
 * Supports configurable rules, cooldowns, and multiple notification channels.
 *
 * @module lib/observability/alerting
 *
 * @example
 * // Configure alerts
 * alertManager.addRule({
 *   id: 'high-error-rate',
 *   name: 'High Error Rate',
 *   condition: (metrics) => metrics.errorRate > 0.05,
 *   severity: 'critical',
 *   cooldown: 300000, // 5 minutes
 *   onTrigger: (alert) => notifySlack(alert),
 * });
 *
 * // Check metrics against rules
 * alertManager.evaluate({ errorRate: 0.1 }); // Triggers alert
 */

import * as React from 'react';

// ============================================================================
// Types
// ============================================================================

export type AlertSeverity = 'info' | 'warning' | 'critical';

export type AlertStatus = 'active' | 'resolved' | 'acknowledged';

export interface AlertRule<T = Record<string, number>> {
  /** Unique identifier */
  id: string;
  /** Human-readable name */
  name: string;
  /** Description of what this alert monitors */
  description?: string;
  /** Condition function that returns true when alert should trigger */
  condition: (metrics: T) => boolean;
  /** Alert severity level */
  severity: AlertSeverity;
  /** Cooldown period in ms before re-triggering */
  cooldown?: number;
  /** Callback when alert is triggered */
  onTrigger?: (alert: Alert) => void;
  /** Callback when alert is resolved */
  onResolve?: (alert: Alert) => void;
  /** Whether the rule is enabled */
  enabled?: boolean;
  /** Tags for categorization */
  tags?: string[];
}

export interface Alert {
  /** Unique alert instance ID */
  id: string;
  /** Rule ID that triggered this alert */
  ruleId: string;
  /** Rule name */
  ruleName: string;
  /** Alert severity */
  severity: AlertSeverity;
  /** Current status */
  status: AlertStatus;
  /** Timestamp when alert was triggered */
  triggeredAt: number;
  /** Timestamp when alert was resolved (if resolved) */
  resolvedAt?: number;
  /** Timestamp when alert was acknowledged (if acknowledged) */
  acknowledgedAt?: number;
  /** User who acknowledged (if acknowledged) */
  acknowledgedBy?: string;
  /** Metrics that triggered the alert */
  triggerMetrics: Record<string, unknown>;
  /** Additional context */
  context?: Record<string, unknown>;
}

export interface AlertManagerConfig {
  /** Default cooldown period in ms */
  defaultCooldown?: number;
  /** Maximum alerts to keep in history */
  maxHistorySize?: number;
  /** Global alert handler */
  onAlert?: (alert: Alert) => void;
  /** Global resolve handler */
  onResolve?: (alert: Alert) => void;
}

export interface AlertStats {
  /** Total alerts triggered */
  totalTriggered: number;
  /** Currently active alerts */
  activeCount: number;
  /** Alerts by severity */
  bySeverity: Record<AlertSeverity, number>;
  /** Alerts by rule */
  byRule: Record<string, number>;
}

// ============================================================================
// Alert Manager Implementation
// ============================================================================

class AlertManager<T = Record<string, number>> {
  private rules: Map<string, AlertRule<T>>;
  private activeAlerts: Map<string, Alert>;
  private alertHistory: Alert[];
  private lastTriggered: Map<string, number>;
  private config: AlertManagerConfig;
  private listeners: Set<(alerts: Alert[]) => void>;

  constructor(config: AlertManagerConfig = {}) {
    this.rules = new Map();
    this.activeAlerts = new Map();
    this.alertHistory = [];
    this.lastTriggered = new Map();
    this.config = {
      defaultCooldown: 60000, // 1 minute
      maxHistorySize: 1000,
      ...config,
    };
    this.listeners = new Set();
  }

  /**
   * Add an alert rule.
   */
  addRule(rule: AlertRule<T>): void {
    this.rules.set(rule.id, {
      enabled: true,
      cooldown: this.config.defaultCooldown,
      ...rule,
    });
  }

  /**
   * Remove an alert rule.
   */
  removeRule(ruleId: string): void {
    this.rules.delete(ruleId);
  }

  /**
   * Enable a rule.
   */
  enableRule(ruleId: string): void {
    const rule = this.rules.get(ruleId);
    if (rule) {
      rule.enabled = true;
    }
  }

  /**
   * Disable a rule.
   */
  disableRule(ruleId: string): void {
    const rule = this.rules.get(ruleId);
    if (rule) {
      rule.enabled = false;
    }
  }

  /**
   * Get all configured rules.
   */
  getRules(): AlertRule<T>[] {
    return Array.from(this.rules.values());
  }

  /**
   * Evaluate metrics against all rules.
   */
  evaluate(metrics: T, context?: Record<string, unknown>): Alert[] {
    const triggeredAlerts: Alert[] = [];

    for (const rule of Array.from(this.rules.values())) {
      if (!rule.enabled) continue;

      const shouldTrigger = rule.condition(metrics);
      const existingAlert = this.activeAlerts.get(rule.id);
      const lastTriggerTime = this.lastTriggered.get(rule.id) ?? 0;
      const cooldown = rule.cooldown ?? this.config.defaultCooldown ?? 0;
      const isInCooldown = Date.now() - lastTriggerTime < cooldown;

      if (shouldTrigger) {
        if (!existingAlert && !isInCooldown) {
          // New alert
          const alert = this.createAlert(rule, metrics, context);
          this.activeAlerts.set(rule.id, alert);
          this.lastTriggered.set(rule.id, Date.now());
          triggeredAlerts.push(alert);

          // Call handlers
          rule.onTrigger?.(alert);
          this.config.onAlert?.(alert);
        }
      } else if (existingAlert && existingAlert.status === 'active') {
        // Resolve alert
        const resolvedAlert: Alert = {
          ...existingAlert,
          status: 'resolved',
          resolvedAt: Date.now(),
        };
        this.activeAlerts.delete(rule.id);
        this.addToHistory(resolvedAlert);

        // Call handlers
        rule.onResolve?.(resolvedAlert);
        this.config.onResolve?.(resolvedAlert);
      }
    }

    this.notifyListeners();
    return triggeredAlerts;
  }

  private createAlert(
    rule: AlertRule<T>,
    metrics: T,
    context?: Record<string, unknown>
  ): Alert {
    const alert: Alert = {
      id: `${rule.id}-${Date.now()}`,
      ruleId: rule.id,
      ruleName: rule.name,
      severity: rule.severity,
      status: 'active',
      triggeredAt: Date.now(),
      triggerMetrics: metrics as Record<string, unknown>,
      context,
    };

    this.addToHistory(alert);
    return alert;
  }

  private addToHistory(alert: Alert): void {
    this.alertHistory.push(alert);

    // Trim history
    if (this.alertHistory.length > (this.config.maxHistorySize ?? 1000)) {
      this.alertHistory = this.alertHistory.slice(-500);
    }
  }

  /**
   * Acknowledge an alert.
   */
  acknowledge(alertId: string, acknowledgedBy?: string): boolean {
    for (const alert of Array.from(this.activeAlerts.values())) {
      if (alert.id === alertId) {
        alert.status = 'acknowledged';
        alert.acknowledgedAt = Date.now();
        alert.acknowledgedBy = acknowledgedBy;
        this.notifyListeners();
        return true;
      }
    }
    return false;
  }

  /**
   * Manually resolve an alert.
   */
  resolve(ruleId: string): boolean {
    const alert = this.activeAlerts.get(ruleId);
    if (alert) {
      const resolvedAlert: Alert = {
        ...alert,
        status: 'resolved',
        resolvedAt: Date.now(),
      };
      this.activeAlerts.delete(ruleId);
      this.addToHistory(resolvedAlert);
      this.notifyListeners();

      const rule = this.rules.get(ruleId);
      rule?.onResolve?.(resolvedAlert);
      this.config.onResolve?.(resolvedAlert);

      return true;
    }
    return false;
  }

  /**
   * Get all active alerts.
   */
  getActiveAlerts(): Alert[] {
    return Array.from(this.activeAlerts.values());
  }

  /**
   * Get alert history.
   */
  getHistory(limit?: number): Alert[] {
    const history = [...this.alertHistory].reverse();
    return limit ? history.slice(0, limit) : history;
  }

  /**
   * Get alert statistics.
   */
  getStats(): AlertStats {
    const stats: AlertStats = {
      totalTriggered: this.alertHistory.length,
      activeCount: this.activeAlerts.size,
      bySeverity: { info: 0, warning: 0, critical: 0 },
      byRule: {},
    };

    for (const alert of Array.from(this.activeAlerts.values())) {
      stats.bySeverity[alert.severity]++;
      stats.byRule[alert.ruleId] = (stats.byRule[alert.ruleId] ?? 0) + 1;
    }

    return stats;
  }

  /**
   * Subscribe to alert changes.
   */
  subscribe(listener: (alerts: Alert[]) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private notifyListeners(): void {
    const alerts = this.getActiveAlerts();
    for (const listener of Array.from(this.listeners)) {
      listener(alerts);
    }
  }

  /**
   * Clear all alerts and history.
   */
  clear(): void {
    this.activeAlerts.clear();
    this.alertHistory = [];
    this.lastTriggered.clear();
    this.notifyListeners();
  }
}

// ============================================================================
// React Hooks
// ============================================================================

/**
 * Hook to access active alerts.
 */
export function useAlerts(): {
  alerts: Alert[];
  stats: AlertStats;
  acknowledge: (alertId: string) => void;
  resolve: (ruleId: string) => void;
} {
  const [alerts, setAlerts] = React.useState<Alert[]>([]);

  React.useEffect(() => {
    // Initial load
    setAlerts(alertManager.getActiveAlerts());

    // Subscribe to changes
    return alertManager.subscribe(setAlerts);
  }, []);

  const acknowledge = React.useCallback((alertId: string) => {
    alertManager.acknowledge(alertId);
  }, []);

  const resolve = React.useCallback((ruleId: string) => {
    alertManager.resolve(ruleId);
  }, []);

  return {
    alerts,
    stats: alertManager.getStats(),
    acknowledge,
    resolve,
  };
}

/**
 * Hook to add a temporary alert rule.
 */
export function useAlertRule<T = Record<string, number>>(
  rule: AlertRule<T>
): void {
  React.useEffect(() => {
    alertManager.addRule(rule as unknown as AlertRule<Record<string, number>>);

    return () => {
      alertManager.removeRule(rule.id);
    };
  }, [rule]);
}

// ============================================================================
// Alert Badge Component
// ============================================================================

export interface AlertBadgeProps {
  /** Additional class names */
  className?: string;
  /** Click handler */
  onClick?: () => void;
}

/**
 * Badge showing active alert count.
 */
export function AlertBadge({ className, onClick }: AlertBadgeProps): React.ReactNode {
  const { alerts, stats } = useAlerts();

  if (alerts.length === 0) return null;

  const hasCritical = stats.bySeverity.critical > 0;
  const hasWarning = stats.bySeverity.warning > 0;

  const bgColor = hasCritical
    ? 'bg-red-500'
    : hasWarning
      ? 'bg-yellow-500'
      : 'bg-blue-500';

  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center justify-center min-w-[20px] h-5 px-1.5 text-xs font-medium text-white rounded-full ${bgColor} ${className ?? ''}`}
    >
      {alerts.length}
    </button>
  );
}

// ============================================================================
// Alert List Component
// ============================================================================

export interface AlertListProps {
  /** Maximum alerts to show */
  maxAlerts?: number;
  /** Additional class names */
  className?: string;
}

/**
 * Component to display active alerts.
 */
export function AlertList({ maxAlerts = 10, className }: AlertListProps): React.ReactNode {
  const { alerts, acknowledge, resolve } = useAlerts();

  const displayAlerts = alerts.slice(0, maxAlerts);

  if (displayAlerts.length === 0) {
    return (
      <div className={`text-center text-gray-500 py-4 ${className ?? ''}`}>
        No active alerts
      </div>
    );
  }

  const severityColors = {
    info: 'border-blue-500 bg-blue-50',
    warning: 'border-yellow-500 bg-yellow-50',
    critical: 'border-red-500 bg-red-50',
  };

  const severityIcons = {
    info: 'ℹ️',
    warning: '⚠️',
    critical: '🚨',
  };

  return (
    <div className={`space-y-2 ${className ?? ''}`}>
      {displayAlerts.map((alert) => (
        <div
          key={alert.id}
          className={`border-l-4 p-3 rounded-r ${severityColors[alert.severity]}`}
        >
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span>{severityIcons[alert.severity]}</span>
                <span className="font-medium">{alert.ruleName}</span>
                {alert.status === 'acknowledged' && (
                  <span className="text-xs px-1.5 py-0.5 bg-gray-200 rounded">
                    Acknowledged
                  </span>
                )}
              </div>
              <div className="text-sm text-gray-600 mt-1">
                Triggered {new Date(alert.triggeredAt).toLocaleString()}
              </div>
            </div>
            <div className="flex gap-2">
              {alert.status === 'active' && (
                <button
                  onClick={() => acknowledge(alert.id)}
                  className="text-xs px-2 py-1 bg-gray-100 hover:bg-gray-200 rounded"
                >
                  Acknowledge
                </button>
              )}
              <button
                onClick={() => resolve(alert.ruleId)}
                className="text-xs px-2 py-1 bg-green-100 hover:bg-green-200 rounded text-green-700"
              >
                Resolve
              </button>
            </div>
          </div>
        </div>
      ))}

      {alerts.length > maxAlerts && (
        <div className="text-center text-sm text-gray-500">
          +{alerts.length - maxAlerts} more alerts
        </div>
      )}
    </div>
  );
}

// ============================================================================
// Predefined Alert Rules
// ============================================================================

export interface StandardMetrics {
  errorRate: number;
  responseTime: number;
  memoryUsage: number;
  cpuUsage: number;
  activeConnections: number;
}

/**
 * Factory for creating common alert rules.
 */
export const AlertRules = {
  /**
   * Alert when error rate exceeds threshold.
   */
  highErrorRate(threshold = 0.05, severity: AlertSeverity = 'critical'): AlertRule<StandardMetrics> {
    return {
      id: 'high-error-rate',
      name: 'High Error Rate',
      description: `Error rate exceeds ${threshold * 100}%`,
      condition: (m) => m.errorRate > threshold,
      severity,
      cooldown: 300000, // 5 minutes
    };
  },

  /**
   * Alert when response time is too slow.
   */
  slowResponseTime(thresholdMs = 3000, severity: AlertSeverity = 'warning'): AlertRule<StandardMetrics> {
    return {
      id: 'slow-response-time',
      name: 'Slow Response Time',
      description: `Response time exceeds ${thresholdMs}ms`,
      condition: (m) => m.responseTime > thresholdMs,
      severity,
      cooldown: 60000, // 1 minute
    };
  },

  /**
   * Alert when memory usage is high.
   */
  highMemoryUsage(threshold = 0.9, severity: AlertSeverity = 'warning'): AlertRule<StandardMetrics> {
    return {
      id: 'high-memory-usage',
      name: 'High Memory Usage',
      description: `Memory usage exceeds ${threshold * 100}%`,
      condition: (m) => m.memoryUsage > threshold,
      severity,
      cooldown: 120000, // 2 minutes
    };
  },

  /**
   * Alert when CPU usage is high.
   */
  highCpuUsage(threshold = 0.8, severity: AlertSeverity = 'warning'): AlertRule<StandardMetrics> {
    return {
      id: 'high-cpu-usage',
      name: 'High CPU Usage',
      description: `CPU usage exceeds ${threshold * 100}%`,
      condition: (m) => m.cpuUsage > threshold,
      severity,
      cooldown: 120000, // 2 minutes
    };
  },
};

// ============================================================================
// Singleton Export
// ============================================================================

export const alertManager = new AlertManager();

export { AlertManager };
