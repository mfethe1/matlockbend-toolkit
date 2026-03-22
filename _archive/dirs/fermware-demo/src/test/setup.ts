import '@testing-library/jest-dom/vitest';

// Recharts' <ResponsiveContainer /> measures DOM sizes. In jsdom (Vitest),
// those measurements can be -1/0, which produces noisy warnings during tests.
// Mock it to provide stable dimensions while keeping the rest of recharts real.
import React from 'react';
import { vi } from 'vitest';

vi.mock('recharts', async () => {
  const actual = await vi.importActual<typeof import('recharts')>('recharts');

  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: React.ReactElement }) => {
      // Recharts typically clones the child and injects width/height.
      return React.cloneElement(children, { width: 800, height: 400 });
    },
  };
});
