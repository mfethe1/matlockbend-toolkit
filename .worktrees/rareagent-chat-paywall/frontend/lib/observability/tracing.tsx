/**
 * @fileoverview Distributed Tracing
 *
 * Provides request correlation and distributed tracing capabilities.
 * Tracks requests across services with trace IDs and spans.
 *
 * @module lib/observability/tracing
 *
 * @example
 * import { tracer } from '@/lib/observability/tracing';
 *
 * // Start a trace for a user action
 * const span = tracer.startSpan('checkout-flow', { orderId: '123' });
 *
 * // Add child spans for individual operations
 * const fetchSpan = span.startChild('fetch-cart');
 * const cart = await fetchCart();
 * fetchSpan.finish();
 *
 * // Finish the parent span
 * span.finish();
 */

import { logger } from './logger';

// =============================================================================
// Types
// =============================================================================

/**
 * Span status
 */
export type SpanStatus = 'ok' | 'error' | 'cancelled';

/**
 * Span context for propagation
 */
export interface SpanContext {
  /** Unique trace ID (shared across all spans in a trace) */
  traceId: string;
  /** Unique span ID */
  spanId: string;
  /** Parent span ID (if any) */
  parentSpanId?: string;
  /** Sampling decision */
  sampled: boolean;
  /** Baggage items (propagated context) */
  baggage?: Record<string, string>;
}

/**
 * Span data for a single operation
 */
export interface SpanData {
  /** Span name/operation */
  name: string;
  /** Span context */
  context: SpanContext;
  /** Start timestamp (Unix ms) */
  startTime: number;
  /** End timestamp (Unix ms) */
  endTime?: number;
  /** Duration in ms */
  duration?: number;
  /** Span status */
  status: SpanStatus;
  /** Tags/attributes */
  tags: Record<string, string | number | boolean>;
  /** Log entries within the span */
  logs: Array<{
    timestamp: number;
    message: string;
    data?: Record<string, unknown>;
  }>;
  /** Error details if status is error */
  error?: {
    name: string;
    message: string;
    stack?: string;
  };
}

/**
 * Tracer configuration
 */
export interface TracerConfig {
  /** Service name */
  serviceName: string;
  /** Service version */
  serviceVersion?: string;
  /** Environment (production, staging, development) */
  environment?: string;
  /** Whether tracing is enabled */
  enabled: boolean;
  /** Sample rate (0-1) */
  sampleRate: number;
  /** Maximum spans to keep in memory */
  maxSpans: number;
  /** Span reporters */
  reporters: SpanReporter[];
  /** Auto-flush interval in ms */
  flushInterval: number;
}

/**
 * Span reporter interface
 */
export interface SpanReporter {
  name: string;
  report(spans: SpanData[]): void | Promise<void>;
}

// =============================================================================
// Utilities
// =============================================================================

/**
 * Generate a unique ID
 */
function generateId(length: number = 16): string {
  const chars = '0123456789abcdef';
  let result = '';
  const array = new Uint8Array(length);
  crypto.getRandomValues(array);
  for (let i = 0; i < length; i++) {
    result += chars[array[i] % 16];
  }
  return result;
}

/**
 * Generate a trace ID (32 hex chars)
 */
function generateTraceId(): string {
  return generateId(32);
}

/**
 * Generate a span ID (16 hex chars)
 */
function generateSpanId(): string {
  return generateId(16);
}

// =============================================================================
// Span Class
// =============================================================================

/**
 * Represents a single span in a trace
 */
export class Span {
  private data: SpanData;
  private tracer: Tracer;
  private finished = false;
  private children: Span[] = [];

  constructor(
    tracer: Tracer,
    name: string,
    context: SpanContext,
    tags?: Record<string, string | number | boolean>
  ) {
    this.tracer = tracer;
    this.data = {
      name,
      context,
      startTime: Date.now(),
      status: 'ok',
      tags: tags ?? {},
      logs: [],
    };
  }

  /**
   * Get span context for propagation
   */
  getContext(): SpanContext {
    return { ...this.data.context };
  }

  /**
   * Get the trace ID
   */
  getTraceId(): string {
    return this.data.context.traceId;
  }

  /**
   * Get the span ID
   */
  getSpanId(): string {
    return this.data.context.spanId;
  }

  /**
   * Set a tag on the span
   */
  setTag(key: string, value: string | number | boolean): this {
    if (!this.finished) {
      this.data.tags[key] = value;
    }
    return this;
  }

  /**
   * Set multiple tags
   */
  setTags(tags: Record<string, string | number | boolean>): this {
    if (!this.finished) {
      Object.assign(this.data.tags, tags);
    }
    return this;
  }

  /**
   * Add a log entry to the span
   */
  log(message: string, data?: Record<string, unknown>): this {
    if (!this.finished) {
      this.data.logs.push({
        timestamp: Date.now(),
        message,
        data,
      });
    }
    return this;
  }

  /**
   * Set span status
   */
  setStatus(status: SpanStatus): this {
    if (!this.finished) {
      this.data.status = status;
    }
    return this;
  }

  /**
   * Record an error on the span
   */
  recordError(error: Error): this {
    if (!this.finished) {
      this.data.status = 'error';
      this.data.error = {
        name: error.name,
        message: error.message,
        stack: error.stack,
      };
      this.setTag('error', true);
      this.setTag('error.type', error.name);
      this.setTag('error.message', error.message);
    }
    return this;
  }

  /**
   * Start a child span
   */
  startChild(
    name: string,
    tags?: Record<string, string | number | boolean>
  ): Span {
    const childContext: SpanContext = {
      traceId: this.data.context.traceId,
      spanId: generateSpanId(),
      parentSpanId: this.data.context.spanId,
      sampled: this.data.context.sampled,
      baggage: this.data.context.baggage,
    };

    const child = new Span(this.tracer, name, childContext, tags);
    this.children.push(child);
    return child;
  }

  /**
   * Finish the span
   */
  finish(): void {
    if (this.finished) return;

    this.finished = true;
    this.data.endTime = Date.now();
    this.data.duration = this.data.endTime - this.data.startTime;

    // Report the span
    this.tracer.reportSpan(this.data);
  }

  /**
   * Get span data (for debugging)
   */
  getData(): SpanData {
    return { ...this.data };
  }

  /**
   * Check if span is finished
   */
  isFinished(): boolean {
    return this.finished;
  }
}

// =============================================================================
// Tracer Class
// =============================================================================

/**
 * Distributed tracer for request correlation
 */
class Tracer {
  private config: TracerConfig;
  private spans: SpanData[] = [];
  private activeSpan: Span | null = null;
  private flushTimer: ReturnType<typeof setInterval> | null = null;

  constructor(config: Partial<TracerConfig> = {}) {
    this.config = {
      serviceName: config.serviceName ?? 'frontend',
      serviceVersion: config.serviceVersion,
      environment: config.environment ?? this.detectEnvironment(),
      enabled: config.enabled ?? true,
      sampleRate: config.sampleRate ?? 1.0,
      maxSpans: config.maxSpans ?? 1000,
      reporters: config.reporters ?? [],
      flushInterval: config.flushInterval ?? 10000,
    };

    if (typeof window !== 'undefined' && this.config.enabled) {
      this.startFlushTimer();
    }
  }

  /**
   * Detect environment
   */
  private detectEnvironment(): string {
    if (typeof process !== 'undefined') {
      return process.env.NODE_ENV ?? 'development';
    }
    return 'development';
  }

  /**
   * Start the flush timer
   */
  private startFlushTimer(): void {
    if (this.flushTimer) return;

    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.config.flushInterval);
  }

  /**
   * Check if trace should be sampled
   */
  private shouldSample(): boolean {
    return Math.random() < this.config.sampleRate;
  }

  /**
   * Configure the tracer
   */
  configure(config: Partial<TracerConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Add a span reporter
   */
  addReporter(reporter: SpanReporter): void {
    this.config.reporters.push(reporter);
  }

  /**
   * Start a new span (root span if no parent)
   */
  startSpan(
    name: string,
    options?: {
      tags?: Record<string, string | number | boolean>;
      parent?: Span | SpanContext;
      baggage?: Record<string, string>;
    }
  ): Span {
    if (!this.config.enabled) {
      // Return a no-op span
      return new Span(this, name, {
        traceId: '',
        spanId: '',
        sampled: false,
      });
    }

    let context: SpanContext;

    if (options?.parent) {
      // Create child span
      const parentContext =
        options.parent instanceof Span
          ? options.parent.getContext()
          : options.parent;

      context = {
        traceId: parentContext.traceId,
        spanId: generateSpanId(),
        parentSpanId: parentContext.spanId,
        sampled: parentContext.sampled,
        baggage: { ...parentContext.baggage, ...options?.baggage },
      };
    } else {
      // Create root span
      context = {
        traceId: generateTraceId(),
        spanId: generateSpanId(),
        sampled: this.shouldSample(),
        baggage: options?.baggage,
      };
    }

    const span = new Span(this, name, context, {
      'service.name': this.config.serviceName,
      'service.version': this.config.serviceVersion ?? '',
      'deployment.environment': this.config.environment ?? '',
      ...options?.tags,
    });

    // Track as active span
    this.activeSpan = span;

    return span;
  }

  /**
   * Get the currently active span
   */
  getActiveSpan(): Span | null {
    return this.activeSpan;
  }

  /**
   * Set the active span
   */
  setActiveSpan(span: Span | null): void {
    this.activeSpan = span;
  }

  /**
   * Run a function within a span context
   */
  async withSpan<T>(
    name: string,
    fn: (span: Span) => Promise<T>,
    options?: {
      tags?: Record<string, string | number | boolean>;
      parent?: Span | SpanContext;
    }
  ): Promise<T> {
    const span = this.startSpan(name, options);
    const previousActive = this.activeSpan;
    this.activeSpan = span;

    try {
      const result = await fn(span);
      span.setStatus('ok');
      return result;
    } catch (error) {
      if (error instanceof Error) {
        span.recordError(error);
      }
      throw error;
    } finally {
      span.finish();
      this.activeSpan = previousActive;
    }
  }

  /**
   * Report a finished span
   */
  reportSpan(span: SpanData): void {
    if (!span.context.sampled) return;

    this.spans.push(span);

    // Enforce max spans limit
    if (this.spans.length > this.config.maxSpans) {
      this.spans = this.spans.slice(-this.config.maxSpans);
    }

    // Log the span
    logger.debug(`Span finished: ${span.name}`, {
      traceId: span.context.traceId,
      spanId: span.context.spanId,
      duration: span.duration,
      status: span.status,
    });
  }

  /**
   * Flush spans to reporters
   */
  async flush(): Promise<void> {
    if (this.spans.length === 0) return;

    const spansToReport = [...this.spans];
    this.spans = [];

    for (const reporter of this.config.reporters) {
      try {
        await reporter.report(spansToReport);
      } catch (error) {
        logger.error('Span reporter failed', error, { reporter: reporter.name });
      }
    }
  }

  /**
   * Get HTTP headers for trace propagation
   */
  getTraceHeaders(span?: Span): Record<string, string> {
    const context = span?.getContext() ?? this.activeSpan?.getContext();
    if (!context || !context.sampled) return {};

    return {
      'x-trace-id': context.traceId,
      'x-span-id': context.spanId,
      'x-parent-span-id': context.parentSpanId ?? '',
      'x-sampled': context.sampled ? '1' : '0',
    };
  }

  /**
   * Extract span context from HTTP headers
   */
  extractContext(headers: Record<string, string | undefined>): SpanContext | null {
    const traceId = headers['x-trace-id'];
    const spanId = headers['x-span-id'];
    const sampled = headers['x-sampled'] === '1';

    if (!traceId || !spanId) return null;

    return {
      traceId,
      spanId,
      parentSpanId: headers['x-parent-span-id'],
      sampled,
    };
  }

  /**
   * Create a traced fetch function
   */
  tracedFetch(
    input: RequestInfo | URL,
    init?: RequestInit
  ): Promise<Response> {
    const url = input instanceof Request ? input.url : input.toString();
    const method = init?.method ?? (input instanceof Request ? input.method : 'GET');

    return this.withSpan(
      `fetch ${method} ${new URL(url).pathname}`,
      async (span) => {
        span.setTags({
          'http.method': method,
          'http.url': url,
        });

        const headers = new Headers(init?.headers);
        const traceHeaders = this.getTraceHeaders(span);
        for (const [key, value] of Object.entries(traceHeaders)) {
          headers.set(key, value);
        }

        const response = await fetch(input, { ...init, headers });

        span.setTags({
          'http.status_code': response.status,
          'http.response_content_length': response.headers.get('content-length') ?? 0,
        });

        if (!response.ok) {
          span.setStatus('error');
          span.setTag('error', true);
        }

        return response;
      }
    );
  }

  /**
   * Get all recorded spans (for debugging)
   */
  getSpans(): SpanData[] {
    return [...this.spans];
  }

  /**
   * Clear all spans
   */
  clear(): void {
    this.spans = [];
    this.activeSpan = null;
  }

  /**
   * Cleanup
   */
  destroy(): void {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
    }
    this.flush();
  }
}

// =============================================================================
// Singleton Instance
// =============================================================================

export const tracer = new Tracer();

/**
 * Create a tracer with custom configuration
 */
export function createTracer(config?: Partial<TracerConfig>): Tracer {
  return new Tracer(config);
}

// =============================================================================
// React Integration
// =============================================================================

import * as React from 'react';

const TracerContext = React.createContext<Tracer>(tracer);

/**
 * Provider for tracer context
 */
export function TracerProvider({
  tracer: customTracer,
  children,
}: {
  tracer?: Tracer;
  children: React.ReactNode;
}) {
  return (
    <TracerContext.Provider value={customTracer ?? tracer}>
      {children}
    </TracerContext.Provider>
  );
}

/**
 * Hook to access tracer
 */
export function useTracer(): Tracer {
  return React.useContext(TracerContext);
}

/**
 * Hook to create a span for a component
 */
export function useSpan(
  name: string,
  options?: {
    tags?: Record<string, string | number | boolean>;
    trackMount?: boolean;
  }
): {
  span: Span | null;
  startSpan: (childName: string, tags?: Record<string, string | number | boolean>) => Span;
} {
  const tracerInstance = useTracer();
  const spanRef = React.useRef<Span | null>(null);

  React.useEffect(() => {
    if (options?.trackMount !== false) {
      spanRef.current = tracerInstance.startSpan(name, { tags: options?.tags });
    }

    return () => {
      if (spanRef.current && !spanRef.current.isFinished()) {
        spanRef.current.finish();
      }
    };
  }, [tracerInstance, name, options?.tags, options?.trackMount]);

  const startSpan = React.useCallback(
    (childName: string, tags?: Record<string, string | number | boolean>) => {
      if (spanRef.current) {
        return spanRef.current.startChild(childName, tags);
      }
      return tracerInstance.startSpan(childName, { tags });
    },
    [tracerInstance]
  );

  return { span: spanRef.current, startSpan };
}
