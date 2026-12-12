// Requirement 7.14: every entry in the living style guide draws.
// Each Name.stories.tsx file under src/ is found and each of its entries is
// drawn here, so a broken entry fails the tests without opening the guide.

import { composeStories, setProjectAnnotations } from "@storybook/react-vite";
import { cleanup, render } from "@testing-library/react";
import type { ComponentType } from "react";
import { afterEach, expect, test, vi } from "vitest";

import * as preview from "../.storybook/preview";

setProjectAnnotations([preview]);

type StoryModule = Parameters<typeof composeStories>[0];
const modules = import.meta.glob<StoryModule>("./**/*.stories.tsx", { eager: true });

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

test("every catalogue entry draws without error", () => {
  const errors = vi.spyOn(console, "error").mockImplementation(() => {});
  const drawn: string[] = [];

  for (const [path, module] of Object.entries(modules)) {
    const stories = composeStories(module) as Record<string, ComponentType>;
    for (const [name, Story] of Object.entries(stories)) {
      const { container } = render(<Story />);
      expect(container.innerHTML, `${path}: ${name} drew nothing`).not.toBe("");
      cleanup();
      drawn.push(`${path}: ${name}`);
    }
  }

  expect(errors.mock.calls, "an entry reported an error while drawing").toEqual([]);
  expect(drawn.length).toBeGreaterThan(0);
});
