// The header's icons are decoration; the buttons around them carry the names.

import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { GearIcon, PadlockIcon } from "./HeaderIcons";

afterEach(cleanup);

test("each icon is drawn in the text colour and hidden from screen readers", () => {
  for (const Icon of [GearIcon, PadlockIcon]) {
    const { container } = render(<Icon size={18} />);
    const svg = container.querySelector("svg");
    expect(svg?.getAttribute("aria-hidden")).toBe("true");
    expect(svg?.getAttribute("width")).toBe("18");
    for (const path of container.querySelectorAll("path")) {
      expect([path.getAttribute("fill"), path.getAttribute("stroke")]).toContain("currentColor");
    }
    cleanup();
  }
});
