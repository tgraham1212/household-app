// Requirement 7.14: every entry in the living style guide draws.
// Each Name.stories.tsx file under src/ is found and each of its entries is
// drawn here, so a broken entry fails the tests without opening the guide.

import { composeStories, setProjectAnnotations } from "@storybook/react-vite";
import { cleanup, render } from "@testing-library/react";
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
  });
});
