/**
 * Performance Budget Configuration
 *
 * Defines thresholds for performance metrics.
 * Used by CI/CD and monitoring tools.
 *
 * @see https://web.dev/performance-budgets-101/
 */

module.exports = {
  // Bundle size budgets (in bytes)
  bundles: {
    // Initial JavaScript bundle
    'main-js': {
      maxSize: 200 * 1024, // 200KB
      warning: 180 * 1024, // 180KB
    },
    // First-party code
    'app-js': {
      maxSize: 150 * 1024, // 150KB
      warning: 130 * 1024, // 130KB
    },
    // Third-party code
    'vendor-js': {
      maxSize: 300 * 1024, // 300KB
      warning: 250 * 1024, // 250KB
    },
    // CSS bundle
    'main-css': {
      maxSize: 50 * 1024, // 50KB
      warning: 40 * 1024, // 40KB
    },
  },

  // Web Vitals budgets
  webVitals: {
    // Largest Contentful Paint
    LCP: {
      good: 2500, // 2.5s
      needsImprovement: 4000, // 4s
    },
    // First Input Delay
    FID: {
      good: 100, // 100ms
      needsImprovement: 300, // 300ms
    },
    // Cumulative Layout Shift
    CLS: {
      good: 0.1,
      needsImprovement: 0.25,
    },
    // Interaction to Next Paint
    INP: {
      good: 200, // 200ms
      needsImprovement: 500, // 500ms
    },
    // Time to First Byte
    TTFB: {
      good: 800, // 800ms
      needsImprovement: 1800, // 1.8s
    },
    // First Contentful Paint
    FCP: {
      good: 1800, // 1.8s
      needsImprovement: 3000, // 3s
    },
  },

  // Page-specific budgets
  pages: {
    '/': {
      // Landing page
      totalSize: 500 * 1024, // 500KB total
      requests: 20,
      LCP: 2000, // Faster than default
    },
    '/login': {
      // Auth pages should be fast
      totalSize: 300 * 1024,
      requests: 15,
      LCP: 1500,
    },
    '/pricing': {
      totalSize: 400 * 1024,
      requests: 15,
      LCP: 2000,
    },
    '/dashboard': {
      // Dashboard can be heavier (authenticated)
      totalSize: 600 * 1024,
      requests: 25,
      LCP: 2500,
    },
  },

  // Resource timing budgets
  resources: {
    images: {
      maxSize: 200 * 1024, // 200KB per image
      formats: ['webp', 'avif'], // Preferred formats
    },
    fonts: {
      maxSize: 100 * 1024, // 100KB total for fonts
      preload: true,
    },
    thirdParty: {
      maxSize: 100 * 1024, // 100KB total for 3rd party
      allowlist: [
        'js.stripe.com',
        'accounts.google.com',
      ],
    },
  },

  // Lighthouse score targets
  lighthouse: {
    performance: 90,
    accessibility: 95,
    bestPractices: 95,
    seo: 90,
  },

  // Runtime performance budgets
  runtime: {
    // JavaScript execution time
    scriptExecution: 500, // 500ms max
    // Layout/paint time
    rendering: 100, // 100ms max
    // Idle callback utilization
    idleTime: 50, // 50ms blocks
  },
};
