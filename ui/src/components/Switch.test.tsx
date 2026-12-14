// A boxed choice of one of a few ways to show something (requirements 11.17 and 11.19).

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Switch } from "./Switch";

afterEach(cleanup);

const OPTIONS = [
  { id: "table", label: "Table" },
  { id: "charts", label: "Charts" },
] as const;

test("marks the chosen option and reports a new one", () => {
  const onChange = vi.fn();
  render(<Switch label="Show as" options={OPTIONS} value="table" onChange={onChange} />);

  const buttons = within(screen.getByRole("group", { name: "Show as" })).getAllByRole("button");
  expect(buttons.map((button) => button.getAttribute("aria-pressed"))).toEqual(["true", "false"]);

  fireEvent.click(screen.getByRole("button", { name: "Charts" }));
  expect(onChange).toHaveBeenCalledWith("charts");
});
