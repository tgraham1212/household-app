import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { MonthStepper } from "./MonthStepper";

afterEach(cleanup);

test("reports previous and next presses, and its buttons have spoken names", () => {
  const onPrevious = vi.fn();
  const onNext = vi.fn();
  render(<MonthStepper label="November 2026" onPrevious={onPrevious} onNext={onNext} />);

  expect(screen.getByText("November 2026")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Previous month" }));
  fireEvent.click(screen.getByRole("button", { name: "Next month" }));
  fireEvent.click(screen.getByRole("button", { name: "Next month" }));

  expect(onPrevious).toHaveBeenCalledTimes(1);
  expect(onNext).toHaveBeenCalledTimes(2);
});

test("a button with nowhere to go is switched off", () => {
  const onNext = vi.fn();
  render(<MonthStepper label="November 2026" onPrevious={() => {}} onNext={onNext} nextDisabled />);

  const next = screen.getByRole("button", { name: "Next month" }) as HTMLButtonElement;
  fireEvent.click(next);

  expect(next.disabled).toBe(true);
  expect(onNext).not.toHaveBeenCalled();
});
