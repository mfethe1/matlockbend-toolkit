import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // Split heavy chart library into separate chunk (364KB)
          'charts': ['recharts'],
          // Split animation library (124KB)
          'animation': ['framer-motion'],
          // Split icon library (3.5KB but helps with caching)
          'icons': ['lucide-react'],
        },
      },
    },
    // Adjust chunk size warning (we've optimized with manual chunks)
    chunkSizeWarningLimit: 600,
  },
})
