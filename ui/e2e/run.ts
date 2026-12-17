// Where this run of the screen-fill check keeps its files: a folder under the system's
// temporary folder, named by playwright.config.ts and handed to the workers through the
// environment.

import { join } from "node:path";

export function runDir(): string {
  const folder = process.env.FILL_RUN_DIR;
  if (!folder) throw new Error("FILL_RUN_DIR is not set: run the check with `npm run test:fill`.");
  return folder;
}

/** The signed-in state the sign-in step saves and every page of the check reuses. */
export function signedInFile(): string {
  return join(runDir(), "signed-in.json");
}
