/**
 * @fileoverview Structured Logging Infrastructure
 *
 * Provides consistent logging across the application with:
 * - Log levels (debug, info, warn, error)
 * - Structured metadata
 * - Environment-aware output
 * - Remote log shipping support
 *
 * @module lib/observability/logger
 *
 * @example
 * import { logger } from '@/lib/observability/logger';
 *
 * logger.info('User logged in', { userId: '123', provider: 'google' });
 * logger.error('Payment failed', { orderId: '456', error: err });
 */

/**
 * Log levels in order of severity
 */
export type LogLevel = 'debug' | 'info' | 'warn' | 'error';

/**
 * Log entry structure
 */
export interface LogEntry {
  level: LogLevel;
  message: string;
  timestamp: string;
  context?: Record<string, unknown>;
  error?: {
    name: string;
    message: string;
    stack?: string;
  };
}

/**
 * Log transport interface for shipping logs
 */
export interface LogTransport {
  name: string;
  send(entry: LogEntry): void | Promise<void>;
}

/**
 * Logger configuration
 */
export interface LoggerConfig {
  /** Minimum log level to output */
  minLevel: LogLevel;
  /** Whether to include timestamps */
  timestamps: boolean;
  /** Whether to output to console */
  console: boolean;
  /** Custom transports for remote logging */
  transports: LogTransport[];
  /** Global context added to all logs */
  globalContext?: Record<string, unknown>;
}

/**
 * Log level numeric values for comparison
 */
const LOG_LEVEL_VALUES: Record<LogLevel, number> = {
  debug: 0,
  info: 1,
  warn: 2,
  error: 3,
};

/**
 * Console colors for different log levels
 */
const LOG_LEVEL_STYLES: Record<LogLevel, string> = {
  debug: 'color: #6b7280',
  info: 'color: #3b82f6',
  warn: 'color: #f59e0b',
  error: 'color: #ef4444',
};

/**
 * Structured logger class
 */
class Logger {
  private config: LoggerConfig;
  private buffer: LogEntry[] = [];
  private flushInterval: ReturnType<typeof setInterval> | null = null;

  constructor(config: Partial<LoggerConfig> = {}) {
    const isDev = typeof process !== 'undefined' && process.env.NODE_ENV === 'development';

    this.config = {
      minLevel: config.minLevel ?? (isDev ? 'debug' : 'info'),
      timestamps: config.timestamps ?? true,
      console: config.console ?? true,
      transports: config.transports ?? [],
      globalContext: config.globalContext,
    };

    // Start flush interval for buffered logs
    if (typeof window !== 'undefined' && this.config.transports.length > 0) {
      this.flushInterval = setInterval(() => this.flush(), 5000);
    }
  }

  /**
   * Update logger configuration
   */
  configure(config: Partial<LoggerConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Add a transport for remote logging
   */
  addTransport(transport: LogTransport): void {
    this.config.transports.push(transport);
  }

  /**
   * Set global context added to all logs
   */
  setGlobalContext(context: Record<string, unknown>): void {
    this.config.globalContext = { ...this.config.globalContext, ...context };
  }

  /**
   * Check if a log level should be output
   */
  private shouldLog(level: LogLevel): boolean {
    return LOG_LEVEL_VALUES[level] >= LOG_LEVEL_VALUES[this.config.minLevel];
  }

  /**
   * Format error for logging
   */
  private formatError(error: unknown): LogEntry['error'] | undefined {
    if (!error) return undefined;

    if (error instanceof Error) {
      return {
        name: error.name,
        message: error.message,
        stack: error.stack,
      };
    }

    return {
      name: 'UnknownError',
      message: String(error),
    };
  }

  /**
   * Create a log entry
   */
  private createEntry(
    level: LogLevel,
    message: string,
    context?: Record<string, unknown>,
    error?: unknown
  ): LogEntry {
    return {
      level,
      message,
      timestamp: new Date().toISOString(),
      context: {
        ...this.config.globalContext,
        ...context,
      },
      error: this.formatError(error),
    };
  }

  /**
   * Output to console
   */
  private consoleOutput(entry: LogEntry): void {
    if (!this.config.console) return;

    const style = LOG_LEVEL_STYLES[entry.level];
    const prefix = this.config.timestamps
      ? `[${entry.timestamp}] [${entry.level.toUpperCase()}]`
      : `[${entry.level.toUpperCase()}]`;

    const args: unknown[] = [`%c${prefix} ${entry.message}`, style];

    if (entry.context && Object.keys(entry.context).length > 0) {
      args.push(entry.context);
    }

    if (entry.error) {
      args.push(entry.error);
    }

    switch (entry.level) {
      case 'debug':
        console.debug(...args);
        break;
      case 'info':
        console.info(...args);
        break;
      case 'warn':
        console.warn(...args);
        break;
      case 'error':
        console.error(...args);
        break;
    }
  }

  /**
   * Send to transports
   */
  private async sendToTransports(entry: LogEntry): Promise<void> {
    for (const transport of this.config.transports) {
      try {
        await transport.send(entry);
      } catch (err) {
        // Don't let transport errors break the app
        console.error(`Log transport ${transport.name} failed:`, err);
      }
    }
  }

  /**
   * Core log method
   */
  private log(
    level: LogLevel,
    message: string,
    context?: Record<string, unknown>,
    error?: unknown
  ): void {
    if (!this.shouldLog(level)) return;

    const entry = this.createEntry(level, message, context, error);

    this.consoleOutput(entry);

    // Buffer for batch transport
    if (this.config.transports.length > 0) {
      this.buffer.push(entry);

      // Immediately flush errors
      if (level === 'error') {
        this.flush();
      }
    }
  }

  /**
   * Flush buffered logs to transports
   */
  async flush(): Promise<void> {
    if (this.buffer.length === 0) return;

    const entries = [...this.buffer];
    this.buffer = [];

    for (const entry of entries) {
      await this.sendToTransports(entry);
    }
  }

  /**
   * Debug level log
   */
  debug(message: string, context?: Record<string, unknown>): void {
    this.log('debug', message, context);
  }

  /**
   * Info level log
   */
  info(message: string, context?: Record<string, unknown>): void {
    this.log('info', message, context);
  }

  /**
   * Warning level log
   */
  warn(message: string, context?: Record<string, unknown>): void {
    this.log('warn', message, context);
  }

  /**
   * Error level log
   */
  error(message: string, error?: unknown, context?: Record<string, unknown>): void {
    this.log('error', message, context, error);
  }

  /**
   * Create a child logger with additional context
   */
  child(context: Record<string, unknown>): ChildLogger {
    return new ChildLogger(this, context);
  }

  /**
   * Cleanup
   */
  destroy(): void {
    if (this.flushInterval) {
      clearInterval(this.flushInterval);
    }
    this.flush();
  }
}

/**
 * Child logger with inherited context
 */
class ChildLogger {
  constructor(
    private parent: Logger,
    private context: Record<string, unknown>
  ) {}

  debug(message: string, context?: Record<string, unknown>): void {
    this.parent.debug(message, { ...this.context, ...context });
  }

  info(message: string, context?: Record<string, unknown>): void {
    this.parent.info(message, { ...this.context, ...context });
  }

  warn(message: string, context?: Record<string, unknown>): void {
    this.parent.warn(message, { ...this.context, ...context });
  }

  error(message: string, error?: unknown, context?: Record<string, unknown>): void {
    this.parent.error(message, error, { ...this.context, ...context });
  }

  child(context: Record<string, unknown>): ChildLogger {
    return new ChildLogger(this.parent, { ...this.context, ...context });
  }
}

// Singleton logger instance
export const logger = new Logger();

/**
 * Create a logger with custom configuration
 */
export function createLogger(config?: Partial<LoggerConfig>): Logger {
  return new Logger(config);
}
