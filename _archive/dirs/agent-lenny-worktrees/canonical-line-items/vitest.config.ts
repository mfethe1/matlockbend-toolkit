import { defineConfig } from "vitest/config";
import path from "path";

export default defineConfig({
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  test: {
    globals: true,
    environment: "node",
    include: ["tests/**/*.test.ts"],
    env: {
      // Prevent Vite's BASE_URL="/" from overriding our test target
      SITE_URL: process.env.SITE_URL || "https://buildbid.app",
    },
  },
});
