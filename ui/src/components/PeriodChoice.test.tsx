// Requirement 11.23: the Overview's periods as words, one chosen at a time.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { PeriodChoice } from "./PeriodChoice";

afterEach(cleanup);

test("offers the five periods and marks the chosen one", () => {
  render(<PeriodChoice value="MTD" onChange={() => {}} />);

  const buttons = within(screen.getByRole("group", { name: "Period" })).getAllByRole("button");
  expect(buttons.map((button) => button.textContent)).toEqual(["MTD", "3M", "6M", "YTD", "1Y"]);
  expect(buttons.map((button) => button.getAttribute("aria-label"))).toEqual([
    "Month to date",
    "3 months",
    "6 months",
    "Year to date",
    "12 months",
  ]);
  const pressed = buttons.filter((button) => button.getAttribute("aria-pressed") === "true");
  expect(pressed.map((button) => button.textContent)).toEqual(["MTD"]);
});

test("reports the period that is chosen", () => {
  const onChange = vi.fn();
  render(<PeriodChoice value="MTD" onChange={onChange} />);

  fireEvent.click(screen.getByRole("button", { name: "Year to date" }));

  expect(onChange).toHaveBeenCalledWith("YTD");
});
