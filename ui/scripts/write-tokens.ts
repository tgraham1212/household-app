// Writes the files generated from the token list. Run with `npm run tokens`
// after any change to src/tokens/tokens.ts or src/tokens/icon.ts.

import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { faviconSvg, tokensCss } from "../src/tokens/generate.ts";

const outputs = [
  ["../src/tokens/tokens.css", tokensCss()],
  ["../public/favicon.svg", faviconSvg()],
] as const;

for (const [relativePath, text] of outputs) {
  const path = fileURLToPath(new URL(relativePath, import.meta.url));
  writeFileSync(path, text, "utf8");
  console.log(`wrote ${path}`);
}
