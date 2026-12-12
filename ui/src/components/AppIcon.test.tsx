import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { faviconSvg } from "../tokens/generate";
import { icon } from "../tokens/icon";
import { AppIcon } from "./AppIcon";

afterEach(cleanup);

test("draws the house on the total line at the size asked for", () => {
  const { container } = render(<AppIcon size={48} />);

  const svg = container.querySelector("svg")!;
  expect(svg.getAttribute("width")).toBe("48");
  expect(svg.getAttribute("viewBox")).toBe("0 0 32 32");
  // Roof and chimney, then the door and the two rules.
  expect(svg.querySelectorAll("path").length).toBe(2);
  expect(svg.querySelectorAll("rect").length).toBe(3);
  expect(svg.querySelector("path")!.getAttribute("d")).toBe(icon.roof.path);
});

test("is silent beside the app name and named when it stands alone", () => {
  const { container } = render(<AppIcon />);
  expect(container.querySelector("svg")!.getAttribute("aria-hidden")).toBe("true");
  cleanup();

  render(<AppIcon title="Household" />);
  expect(screen.getByRole("img", { name: "Household" })).toBeTruthy();
});

test("the browser-tab icon uses the same drawing", () => {
  const favicon = faviconSvg();
  expect(favicon).toContain(`d="${icon.roof.path}"`);
  expect(favicon).toContain(`d="${icon.chimney.path}"`);
  for (const rule of icon.rules) {
    expect(favicon).toContain(`x="${rule.x}" y="${rule.y}" width="${rule.width}" height="${rule.height}"`);
  }
});
