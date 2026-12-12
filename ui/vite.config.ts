import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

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
  },
});
