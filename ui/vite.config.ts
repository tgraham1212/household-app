import react from "@vitejs/plugin-react";
import { configDefaults, defineConfig } from "vitest/config";

// In development the screen runs on Vite's local server and forwards API
// requests to the engine. For normal use the engine serves the built files.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api": "http://127.0.0.1:8321",
    },
  },
  test: {
    environment: "jsdom",
    // The screen-fill check (e2e/*.spec.ts) runs in a real browser through Playwright
    // (npm run test:fill); only its arithmetic is tested here.
    exclude: [...configDefaults.exclude, "e2e/**/*.spec.ts"],
  },
});
