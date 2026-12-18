// Requirement 7.14: every entry in the living style guide draws.
// Each Name.stories.tsx file under src/ is found and each of its entries is
// drawn here, so a broken entry fails the tests without opening the guide.

import { composeStories, setProjectAnnotations } from "@storybook/react-vite";
import { cleanup, fireEvent, render } from "@testing-library/react";
import type { ComponentType } from "react";
import { afterEach, describe, expect, test, vi } from "vitest";

import * as preview from "../.storybook/preview";

setProjectAnnotations([preview]);

type StoryModule = Parameters<typeof composeStories>[0];
const modules = import.meta.glob<StoryModule>("./**/*.stories.tsx", { eager: true });

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

// Some entries draw a whole screen, which takes several seconds on CI's slower machines, so each
// has the same 30 s limit as the other whole-screen tests.
const WHOLE_SCREEN_LIMIT = 30_000;

// One test for each entry, so each has its own time limit and a broken one is named.
const entries = Object.entries(modules).flatMap(([path, module]) =>
  Object.entries(composeStories(module) as Record<string, ComponentType>).map(
    ([name, Story]) => [`${path}: ${name}`, Story] as const,
  ),
);

describe("every catalogue entry draws without error", () => {
  test("the style guide has entries", () => {
    expect(entries.length).toBeGreaterThan(0);
  });

  test.each(entries)("%s", (_name, Story) => {
    const errors = vi.spyOn(console, "error").mockImplementation(() => {});

    const { container } = render(<Story />);

    expect(container.innerHTML, "drew nothing").not.toBe("");
    expect(errors.mock.calls, "reported an error while drawing").toEqual([]);
  }, WHOLE_SCREEN_LIMIT);
});

// A row that opens or is chosen answers a click anywhere in it, not only a click on its small
// control (the rule is in docs/style-guide.md). Each entry is drawn with its handlers swapped
// for spies. For every row whose first-cell control calls a handler, a click on a plain cell of the same
// row must call the same handler with the same value.
describe("rows that open or are chosen answer a click anywhere in them", () => {
  const isControl = (element: Element) => element.matches("button, a, input, select, textarea, label");

  test.each(entries)("%s", (_name, Story) => {
    const handlers = Object.entries((Story as { args?: Record<string, unknown> }).args ?? {}).filter(
      ([name, value]) => /^on[A-Z]/.test(name) && typeof value === "function",
    );
    const spies = Object.fromEntries(handlers.map(([name]) => [name, vi.fn()]));
    const { container } = render(<Story {...spies} />);
    const called = () => Object.values(spies).flatMap((spy) => spy.mock.calls);

    for (const row of Array.from(container.querySelectorAll("tbody tr"))) {
      // The control that names the row sits in its first cell; buttons further along (Renew,
      // Change, move up) are separate actions and are left alone.
      const control = row.children[0]?.querySelector("button");
      const plainCell = Array.from(row.children)
        .reverse()
        .find((cell) => !cell.querySelector("button, a, input, select, textarea, label") && !isControl(cell));
      if (!control || !plainCell) continue;

      Object.values(spies).forEach((spy) => spy.mockClear());
      fireEvent.click(control);
      const fromControl = called();
      if (fromControl.length === 0) continue; // the control does not open or choose anything

      Object.values(spies).forEach((spy) => spy.mockClear());
      fireEvent.click(plainCell);
      expect(called(), `a click on "${plainCell.textContent}" in the row "${row.textContent}" did not do what its control does`).toEqual(
        fromControl,
      );
    }
  }, WHOLE_SCREEN_LIMIT);
});
