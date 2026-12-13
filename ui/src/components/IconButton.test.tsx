// An icon button has a name that screen readers say and a tooltip shows.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { GearIcon } from "./HeaderIcons";
import { IconButton } from "./IconButton";

afterEach(cleanup);

test("is named by its label, shows it on hover and reports a press", () => {
  const onClick = vi.fn();
  render(
    <IconButton label="Settings" onClick={onClick}>
      <GearIcon />
    </IconButton>,
  );

  const button = screen.getByRole("button", { name: "Settings" });
  expect(button.getAttribute("title")).toBe("Settings");
  expect(button.getAttribute("aria-current")).toBeNull();
  fireEvent.click(button);
  expect(onClick).toHaveBeenCalledTimes(1);
});

test("marks the button whose place is open", () => {
  render(
    <IconButton label="Settings" current>
      <GearIcon />
    </IconButton>,
  );

  expect(screen.getByRole("button", { name: "Settings" }).getAttribute("aria-current")).toBe("page");
});
