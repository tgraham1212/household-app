// The screen-fill check (requirements 7.20 to 7.22; docs/style-guide.md, "Filling the
// window"). Run it with `npm run test:fill`, which builds the screen first.
//
// It starts its own engine on a fresh demo profile in a new folder under the system's
// temporary folder, never the owner's data folder, and drives the Edge already installed
// on the PC (on GitHub, the one on the Windows machine). No browser is downloaded.

import { randomBytes } from "node:crypto";
import { readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { defineConfig } from "@playwright/test";
import { signedInFile } from "./e2e/run";

const RUN_PREFIX = "household-fill-";

// The configuration is read by the runner and again by each worker. The first read picks
// the run's folder, port and start key, and clears away the folders of earlier runs; the
// workers inherit the choices through the environment.
if (!process.env.FILL_RUN_DIR) {
  for (const old of readdirSync(tmpdir()).filter((name) => name.startsWith(RUN_PREFIX))) {
    rmSync(join(tmpdir(), old), { recursive: true, force: true });
  }
  process.env.FILL_RUN_DIR = join(tmpdir(), `${RUN_PREFIX}${Date.now()}-${process.pid}`);
}
process.env.FILL_START_KEY ??= randomBytes(32).toString("base64url");
process.env.FILL_PORT ??= "8791";

const port = Number(process.env.FILL_PORT);
const runDir = process.env.FILL_RUN_DIR;

export default defineConfig({
  testDir: "e2e",
  testMatch: /.*\.(spec|setup)\.ts$/,
  outputDir: join(runDir, "results"),
  timeout: 10 * 60_000,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  globalTeardown: "./e2e/teardown.ts",
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    channel: "msedge",
    headless: true,
    deviceScaleFactor: 1,
  },
  projects: [
    { name: "sign-in", testMatch: /sign-in\.setup\.ts$/ },
    {
      name: "1280x800",
      testMatch: /\.spec\.ts$/,
      dependencies: ["sign-in"],
      use: { viewport: { width: 1280, height: 800 }, storageState: signedInFile() },
    },
    {
      name: "2560x1440",
      testMatch: /\.spec\.ts$/,
      dependencies: ["sign-in"],
      use: { viewport: { width: 2560, height: 1440 }, storageState: signedInFile() },
    },
  ],
  webServer: {
    command: `uv run household --demo --no-browser --port ${port}`,
    cwd: resolve(import.meta.dirname, ".."),
    url: `http://127.0.0.1:${port}/`,
    timeout: 180_000,
    reuseExistingServer: false,
    stdout: "ignore",
    stderr: "pipe",
    env: {
      HOUSEHOLD_DATA_DIR: join(runDir, "data"),
      HOUSEHOLD_START_KEY: process.env.FILL_START_KEY,
    },
  },
});
