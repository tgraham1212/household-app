// Signs in once with the start key the check gave its engine, and saves the signed-in
// state for every page of the check: the key works only once (requirement 5.9).

import { expect, test as setup } from "@playwright/test";
import { signedInFile } from "./run";

setup("sign in to the demo", async ({ page }) => {
  await page.goto(`/enter?key=${process.env.FILL_START_KEY}`);
  await expect(page.getByText("demo profile, read-only")).toBeVisible({ timeout: 60_000 });
  await page.context().storageState({ path: signedInFile() });
});
