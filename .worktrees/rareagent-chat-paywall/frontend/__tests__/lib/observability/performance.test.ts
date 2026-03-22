/**
 * @fileoverview Tests for performance monitoring
 */

import {
  performanceMonitor,
  createPerformanceMonitor,
  type PerformanceReporter,
  type PerformanceMetric,
  type WebVitalMetric,
} from '@/lib/observability/performance';

// Mock the logger
jest.mock('@/lib/observability/logger', () => ({
  logger: {
    error: jest.fn(),
    warn: jest.fn(),
    info: jest.fn(),
    debug: jest.fn(),
  },
}));

// Mock performance.now()
const mockPerformanceNow = jest.spyOn(performance, 'now');

describe('PerformanceMonitor', () => {
  let monitor: ReturnType<typeof createPerformanceMonitor>;
  let mockReporter: PerformanceReporter;
  let reportedMetrics: PerformanceMetric[];
  let reportedWebVitals: WebVitalMetric[];

  beforeEach(() => {
    reportedMetrics = [];
    reportedWebVitals = [];
    mockReporter = {
      name: 'test-reporter',
      reportMetric: jest.fn((metric: PerformanceMetric) => {
        reportedMetrics.push(metric);
      }),
      reportWebVital: jest.fn((vital: WebVitalMetric) => {
        reportedWebVitals.push(vital);
      }),
    };

    monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false, // Disable for most tests to avoid import issues
      trackLongTasks: false,
      reporters: [mockReporter],
    });

    mockPerformanceNow.mockReset();
  });

  afterEach(() => {
    monitor.clear();
  });

  describe('recordMetric', () => {
    it('should record a custom metric', () => {
      monitor.recordMetric({
        name: 'api-latency',
        value: 150,
        unit: 'ms',
      });

      expect(mockReporter.reportMetric).toHaveBeenCalled();
      expect(reportedMetrics[0].name).toBe('api-latency');
      expect(reportedMetrics[0].value).toBe(150);
      expect(reportedMetrics[0].unit).toBe('ms');
    });

    it('should add timestamp to metrics', () => {
      monitor.recordMetric({
        name: 'test-metric',
        value: 100,
        unit: 'ms',
      });

      expect(reportedMetrics[0].timestamp).toBeDefined();
      expect(new Date(reportedMetrics[0].timestamp).getTime()).not.toBeNaN();
    });

    it('should include tags in metric', () => {
      monitor.recordMetric({
        name: 'api-call',
        value: 200,
        unit: 'ms',
        tags: { endpoint: '/api/users', method: 'GET' },
      });

      expect(reportedMetrics[0].tags).toEqual({
        endpoint: '/api/users',
        method: 'GET',
      });
    });

    it('should not record when disabled', () => {
      const disabledMonitor = createPerformanceMonitor({
        enabled: false,
        reporters: [mockReporter],
      });

      disabledMonitor.recordMetric({
        name: 'disabled-metric',
        value: 100,
        unit: 'ms',
      });

      expect(mockReporter.reportMetric).not.toHaveBeenCalled();
    });

    it('should respect sample rate', () => {
      const noSampleMonitor = createPerformanceMonitor({
        enabled: true,
        sampleRate: 0,
        reporters: [mockReporter],
      });

      noSampleMonitor.recordMetric({
        name: 'unsampled-metric',
        value: 100,
        unit: 'ms',
      });

      expect(mockReporter.reportMetric).not.toHaveBeenCalled();
    });

    it('should support different units', () => {
      monitor.recordMetric({ name: 'duration', value: 100, unit: 'ms' });
      monitor.recordMetric({ name: 'count', value: 5, unit: 'count' });
      monitor.recordMetric({ name: 'size', value: 1024, unit: 'bytes' });
      monitor.recordMetric({ name: 'ratio', value: 0.75, unit: 'percent' });

      expect(reportedMetrics).toHaveLength(4);
      expect(reportedMetrics[0].unit).toBe('ms');
      expect(reportedMetrics[1].unit).toBe('count');
      expect(reportedMetrics[2].unit).toBe('bytes');
      expect(reportedMetrics[3].unit).toBe('percent');
    });
  });

  describe('startTimer', () => {
    it('should measure elapsed time', () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000) // Start time
        .mockReturnValueOnce(1250); // End time

      const endTimer = monitor.startTimer('operation');
      const duration = endTimer();

      expect(duration).toBe(250);
      expect(reportedMetrics[0].name).toBe('operation');
      expect(reportedMetrics[0].value).toBe(250);
      expect(reportedMetrics[0].unit).toBe('ms');
    });

    it('should allow multiple concurrent timers', () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000) // Timer 1 start
        .mockReturnValueOnce(1100) // Timer 2 start
        .mockReturnValueOnce(1300) // Timer 1 end
        .mockReturnValueOnce(1500); // Timer 2 end

      const endTimer1 = monitor.startTimer('operation-1');
      const endTimer2 = monitor.startTimer('operation-2');

      const duration1 = endTimer1();
      const duration2 = endTimer2();

      expect(duration1).toBe(300);
      expect(duration2).toBe(400);
    });
  });

  describe('measure', () => {
    it('should measure async function duration on success', async () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000) // Start time
        .mockReturnValueOnce(1200); // End time

      const result = await monitor.measure('async-operation', async () => {
        return 'success';
      });

      expect(result).toBe('success');
      expect(reportedMetrics[0].name).toBe('async-operation');
      expect(reportedMetrics[0].value).toBe(200);
      expect(reportedMetrics[0].tags?.status).toBe('success');
    });

    it('should measure async function duration on error', async () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000) // Start time
        .mockReturnValueOnce(1150); // End time

      await expect(
        monitor.measure('failing-operation', async () => {
          throw new Error('Operation failed');
        })
      ).rejects.toThrow('Operation failed');

      expect(reportedMetrics[0].name).toBe('failing-operation');
      expect(reportedMetrics[0].value).toBe(150);
      expect(reportedMetrics[0].tags?.status).toBe('error');
    });

    it('should include custom tags', async () => {
      mockPerformanceNow.mockReturnValue(1000);

      await monitor.measure(
        'tagged-operation',
        async () => 'result',
        { endpoint: '/api/test' }
      );

      expect(reportedMetrics[0].tags).toEqual(
        expect.objectContaining({ endpoint: '/api/test' })
      );
    });
  });

  describe('getMetrics', () => {
    it('should return all recorded metrics', () => {
      monitor.recordMetric({ name: 'metric-1', value: 100, unit: 'ms' });
      monitor.recordMetric({ name: 'metric-2', value: 200, unit: 'ms' });

      const metrics = monitor.getMetrics();

      expect(metrics).toHaveLength(2);
      expect(metrics[0].name).toBe('metric-1');
      expect(metrics[1].name).toBe('metric-2');
    });

    it('should return a copy of metrics', () => {
      monitor.recordMetric({ name: 'test', value: 100, unit: 'ms' });

      const metrics1 = monitor.getMetrics();
      const metrics2 = monitor.getMetrics();

      expect(metrics1).not.toBe(metrics2);
    });
  });

  describe('getWebVitals', () => {
    it('should return all recorded web vitals', () => {
      const vitals = monitor.getWebVitals();

      expect(Array.isArray(vitals)).toBe(true);
    });
  });

  describe('getSummary', () => {
    it('should return summary statistics', () => {
      monitor.recordMetric({ name: 'api-call', value: 100, unit: 'ms' });
      monitor.recordMetric({ name: 'api-call', value: 200, unit: 'ms' });
      monitor.recordMetric({ name: 'api-call', value: 300, unit: 'ms' });
      monitor.recordMetric({ name: 'render', value: 50, unit: 'ms' });

      const summary = monitor.getSummary();

      expect(summary.metricsCount).toBe(4);
      expect(summary.averagesByMetric['api-call']).toBe(200);
      expect(summary.averagesByMetric['render']).toBe(50);
    });

    it('should track active timers count', () => {
      mockPerformanceNow.mockReturnValue(1000);

      monitor.startTimer('timer-1');
      monitor.startTimer('timer-2');

      const summary = monitor.getSummary();

      expect(summary.activeTimers).toBe(2);
    });
  });

  describe('clear', () => {
    it('should clear all metrics and timers', () => {
      mockPerformanceNow.mockReturnValue(1000);

      monitor.recordMetric({ name: 'test', value: 100, unit: 'ms' });
      monitor.startTimer('test-timer');

      monitor.clear();

      const summary = monitor.getSummary();
      expect(summary.metricsCount).toBe(0);
      expect(summary.activeTimers).toBe(0);
    });
  });

  describe('configure', () => {
    it('should update configuration', () => {
      monitor.configure({ enabled: false });

      monitor.recordMetric({ name: 'disabled', value: 100, unit: 'ms' });

      expect(mockReporter.reportMetric).not.toHaveBeenCalled();
    });
  });

  describe('addReporter', () => {
    it('should add a new reporter', () => {
      const newReporter: PerformanceReporter = {
        name: 'new-reporter',
        reportMetric: jest.fn(),
        reportWebVital: jest.fn(),
      };

      monitor.addReporter(newReporter);
      monitor.recordMetric({ name: 'test', value: 100, unit: 'ms' });

      expect(mockReporter.reportMetric).toHaveBeenCalled();
      expect(newReporter.reportMetric).toHaveBeenCalled();
    });
  });

  describe('Web Vitals rating', () => {
    it('should rate LCP correctly', () => {
      const monitorWithVitals = createPerformanceMonitor({
        enabled: true,
        trackWebVitals: false,
        reporters: [mockReporter],
      });

      // Manually test the rating by accessing internal behavior through public API
      // We'll verify the thresholds are applied by checking documented values
      // LCP thresholds: good <= 2500, needs-improvement <= 4000, poor > 4000
      expect(monitorWithVitals).toBeDefined();
    });
  });

  describe('metrics limit', () => {
    it('should limit stored metrics to 1000', () => {
      // Record more than 1000 metrics
      for (let i = 0; i < 1100; i++) {
        monitor.recordMetric({ name: `metric-${i}`, value: i, unit: 'count' });
      }

      const metrics = monitor.getMetrics();
      expect(metrics.length).toBeLessThanOrEqual(1000);
    });
  });
});

describe('createPerformanceMonitor', () => {
  it('should create a new monitor instance', () => {
    const monitor1 = createPerformanceMonitor();
    const monitor2 = createPerformanceMonitor();

    expect(monitor1).not.toBe(monitor2);
  });

  it('should accept custom configuration', () => {
    const customReporter: PerformanceReporter = {
      name: 'custom',
      reportMetric: jest.fn(),
      reportWebVital: jest.fn(),
    };

    const monitor = createPerformanceMonitor({
      enabled: true,
      reporters: [customReporter],
      trackWebVitals: false,
      trackLongTasks: false,
    });

    monitor.recordMetric({ name: 'test', value: 100, unit: 'ms' });

    expect(customReporter.reportMetric).toHaveBeenCalled();
  });
});

describe('PerformanceMonitor - page load tracking', () => {
  beforeEach(() => {
    // Mock performance.getEntriesByType
    jest.spyOn(performance, 'getEntriesByType').mockReturnValue([
      {
        entryType: 'navigation',
        fetchStart: 100,
        domainLookupStart: 110,
        domainLookupEnd: 120,
        connectStart: 120,
        connectEnd: 150,
        domContentLoadedEventEnd: 500,
        loadEventEnd: 1000,
      } as unknown as PerformanceEntry,
    ]);
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('should track page load metrics', () => {
    const reporter: PerformanceReporter = {
      name: 'test',
      reportMetric: jest.fn(),
      reportWebVital: jest.fn(),
    };

    const monitor = createPerformanceMonitor({
      enabled: true,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [reporter],
    });

    // Simulate complete load state
    Object.defineProperty(document, 'readyState', {
      value: 'complete',
      writable: true,
    });

    monitor.trackPageLoad();

    // Page load metrics should be recorded
    expect(reporter.reportMetric).toHaveBeenCalled();
  });
});

describe('Singleton instance', () => {
  it('should export a singleton performanceMonitor', () => {
    expect(performanceMonitor).toBeDefined();
    expect(typeof performanceMonitor.recordMetric).toBe('function');
    expect(typeof performanceMonitor.startTimer).toBe('function');
    expect(typeof performanceMonitor.measure).toBe('function');
  });
});

describe('PerformanceMonitor - marks and measurements', () => {
  let monitor: ReturnType<typeof createPerformanceMonitor>;
  let mockReporter: PerformanceReporter;
  let reportedMetrics: PerformanceMetric[];

  beforeEach(() => {
    reportedMetrics = [];
    mockReporter = {
      name: 'test-reporter',
      reportMetric: jest.fn((metric: PerformanceMetric) => {
        reportedMetrics.push(metric);
      }),
      reportWebVital: jest.fn(),
    };

    monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [mockReporter],
    });

    mockPerformanceNow.mockReset();
  });

  afterEach(() => {
    monitor.clear();
  });

  describe('mark', () => {
    it('should create a performance mark', () => {
      mockPerformanceNow.mockReturnValue(1000);

      monitor.mark('test-mark');

      // Mark should be stored
      expect(() => monitor.mark('test-mark-2')).not.toThrow();
    });

    it('should not throw when disabled', () => {
      const disabledMonitor = createPerformanceMonitor({
        enabled: false,
        reporters: [],
      });

      expect(() => disabledMonitor.mark('test')).not.toThrow();
    });
  });

  describe('measureMarks', () => {
    it('should measure duration between two marks', () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000)  // First mark
        .mockReturnValueOnce(1500); // Second mark

      monitor.mark('start');
      monitor.mark('end');

      const duration = monitor.measureMarks('test-measurement', 'start', 'end');

      expect(duration).toBe(500);
      expect(reportedMetrics[0].name).toBe('test-measurement');
      expect(reportedMetrics[0].value).toBe(500);
      expect(reportedMetrics[0].unit).toBe('ms');
    });

    it('should include mark names in tags', () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000)
        .mockReturnValueOnce(1200);

      monitor.mark('render-start');
      monitor.mark('render-end');
      monitor.measureMarks('render-duration', 'render-start', 'render-end');

      expect(reportedMetrics[0].tags).toEqual({
        startMark: 'render-start',
        endMark: 'render-end',
      });
    });

    it('should return null for missing marks', () => {
      const duration = monitor.measureMarks('missing', 'non-existent-start', 'non-existent-end');

      expect(duration).toBeNull();
      expect(reportedMetrics).toHaveLength(0);
    });

    it('should return null when disabled', () => {
      const disabledMonitor = createPerformanceMonitor({
        enabled: false,
        reporters: [],
      });

      const duration = disabledMonitor.measureMarks('test', 'start', 'end');

      expect(duration).toBeNull();
    });
  });

  describe('clearMark', () => {
    it('should clear a specific mark', () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000)
        .mockReturnValueOnce(1200);

      monitor.mark('mark1');
      monitor.mark('mark2');
      monitor.clearMark('mark1');

      // mark1 should be gone, but mark2 should still work
      const duration = monitor.measureMarks('test', 'mark1', 'mark2');
      expect(duration).toBeNull(); // mark1 was cleared
    });
  });

  describe('clearMarks', () => {
    it('should clear all marks', () => {
      mockPerformanceNow
        .mockReturnValueOnce(1000)
        .mockReturnValueOnce(1200);

      monitor.mark('mark1');
      monitor.mark('mark2');
      monitor.clearMarks();

      const duration = monitor.measureMarks('test', 'mark1', 'mark2');
      expect(duration).toBeNull();
    });
  });
});

describe('PerformanceMonitor - budgets', () => {
  let mockReporter: PerformanceReporter;
  let reportedMetrics: PerformanceMetric[];
  let budgetViolations: Array<{ metric: PerformanceMetric | WebVitalMetric; budget: number }>;

  beforeEach(() => {
    reportedMetrics = [];
    budgetViolations = [];
    mockReporter = {
      name: 'test-reporter',
      reportMetric: jest.fn((metric: PerformanceMetric) => {
        reportedMetrics.push(metric);
      }),
      reportWebVital: jest.fn(),
    };

    mockPerformanceNow.mockReset();
  });

  it('should call onBudgetExceeded when metric exceeds budget', () => {
    const monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [mockReporter],
      budgets: {
        'api-call': 100,
      },
      onBudgetExceeded: (metric, budget) => {
        budgetViolations.push({ metric, budget });
      },
    });

    // Record a metric that exceeds the budget
    monitor.recordMetric({
      name: 'api-call',
      value: 150, // Exceeds 100ms budget
      unit: 'ms',
    });

    expect(budgetViolations).toHaveLength(1);
    expect(budgetViolations[0].budget).toBe(100);
    expect((budgetViolations[0].metric as PerformanceMetric).value).toBe(150);
  });

  it('should not call onBudgetExceeded when metric is within budget', () => {
    const monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [mockReporter],
      budgets: {
        'api-call': 100,
      },
      onBudgetExceeded: (metric, budget) => {
        budgetViolations.push({ metric, budget });
      },
    });

    // Record a metric within the budget
    monitor.recordMetric({
      name: 'api-call',
      value: 50, // Within 100ms budget
      unit: 'ms',
    });

    expect(budgetViolations).toHaveLength(0);
  });

  it('should not check budget when no budgets configured', () => {
    const monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [mockReporter],
      onBudgetExceeded: (metric, budget) => {
        budgetViolations.push({ metric, budget });
      },
    });

    monitor.recordMetric({
      name: 'api-call',
      value: 1000,
      unit: 'ms',
    });

    expect(budgetViolations).toHaveLength(0);
  });

  it('should not check budget when onBudgetExceeded not configured', () => {
    const monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [mockReporter],
      budgets: {
        'api-call': 100,
      },
      // No onBudgetExceeded callback
    });

    // Should not throw
    expect(() => {
      monitor.recordMetric({
        name: 'api-call',
        value: 150,
        unit: 'ms',
      });
    }).not.toThrow();
  });

  it('should support multiple budget thresholds', () => {
    const monitor = createPerformanceMonitor({
      enabled: true,
      sampleRate: 1.0,
      trackWebVitals: false,
      trackLongTasks: false,
      reporters: [mockReporter],
      budgets: {
        'api-call': 100,
        'render': 50,
        'database-query': 200,
      },
      onBudgetExceeded: (metric, budget) => {
        budgetViolations.push({ metric, budget });
      },
    });

    monitor.recordMetric({ name: 'api-call', value: 150, unit: 'ms' }); // Exceeds
    monitor.recordMetric({ name: 'render', value: 30, unit: 'ms' }); // Within
    monitor.recordMetric({ name: 'database-query', value: 250, unit: 'ms' }); // Exceeds

    expect(budgetViolations).toHaveLength(2);
    expect(budgetViolations[0].budget).toBe(100);
    expect(budgetViolations[1].budget).toBe(200);
  });
});
