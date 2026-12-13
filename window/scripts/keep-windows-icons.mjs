// Tauri's icon tool writes icon sets for every system it supports. The window
// program runs on Windows only, so everything but the Windows files is removed.
import { readdirSync, rmSync } from "node:fs";
import { join } from "node:path";

const icons = join(import.meta.dirname, "..", "src-tauri", "icons");
const keep = new Set(["icon.ico", "icon.png", "32x32.png", "128x128.png"]);

for (const name of readdirSync(icons)) {
  if (!keep.has(name)) rmSync(join(icons, name), { recursive: true, force: true });
}
console.log(`Kept in src-tauri/icons: ${readdirSync(icons).sort().join(", ")}`);
