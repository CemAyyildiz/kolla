import { defineConfig } from "vitest/config";
import { loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// API_TARGET lets local dev point at a backend on another port (default: localhost:8000).
export default defineConfig(({ mode }) => {
  const target = loadEnv(mode, ".", "API_").API_TARGET ?? "http://localhost:8000";
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: { "/api": { target, changeOrigin: true, ws: true } },
    },
    test: {
      environment: "jsdom",
      include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
    },
  };
});
