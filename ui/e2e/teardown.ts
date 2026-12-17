// After the check: the run's folder (its demo profile and results) is removed. The engine
// may still hold a file open for a moment as it stops, so a folder that can't be removed
// yet is left in the temporary folder and removed by the next run.

import { rm } from "node:fs/promises";
import { runDir } from "./run";

export default async function teardown() {
  await rm(runDir(), { recursive: true, force: true, maxRetries: 5, retryDelay: 500 }).catch(() => undefined);
}
