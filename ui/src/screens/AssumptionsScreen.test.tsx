// Requirement 12.41: Settings › Assumptions holds the tax rates.

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { taxRates } from "../fixtures/sample";
import { AssumptionsScreen, rateIsGood } from "./AssumptionsScreen";

afterEach(cleanup);

const field = (label: string) => screen.getByLabelText(label) as HTMLInputElement;

test("holds the tax rates", async () => {
  const onSave = vi.fn(() => Promise.resolve());
  const onDefaults = vi.fn(() => Promise.resolve());
  render(<AssumptionsScreen rates={taxRates} onSave={onSave} onDefaults={onDefaults} />);

  // 22%, 15% and 5% to start; nothing to save and the defaults already in place.
  expect([field("Income and short-term gains, %"), field("Long-term gains, %"), field("State, %")].map((input) => input.value)).toEqual([
    "22",
    "15",
    "5",
  ]);
  const save = screen.getByRole("button", { name: "Save" }) as HTMLButtonElement;
  const defaults = screen.getByRole("button", { name: "Put back the defaults" }) as HTMLButtonElement;
  expect(save.disabled).toBe(true);
  expect(defaults.disabled).toBe(true);

  // A new long-term rate of 20 is sent.
  fireEvent.change(field("Long-term gains, %"), { target: { value: "20" } });
  fireEvent.click(save);
  expect(onSave).toHaveBeenLastCalledWith({ income: "22", long_term: "20", state: "5" });
  await waitFor(() => expect(save.disabled).toBe(false));

  // 75 for the state is refused here, and the field says why.
  fireEvent.change(field("State, %"), { target: { value: "75" } });
  fireEvent.click(save);
  expect(onSave).toHaveBeenCalledTimes(1);
  expect(field("State, %").getAttribute("aria-invalid")).toBe("true");
  expect(screen.getByText("Must be from 0 to 60, to 2 decimal places.")).toBeTruthy();
  cleanup();

  // Rates kept away from the defaults can be put back.
  render(<AssumptionsScreen rates={{ ...taxRates, long_term: "20" }} onSave={onSave} onDefaults={onDefaults} />);
  fireEvent.click(screen.getByRole("button", { name: "Put back the defaults" }));
  expect(onDefaults).toHaveBeenCalledTimes(1);
});

test("a rate is from 0 to 60 to 2 decimal places", () => {
  expect(["0", "5", "22", "60", "15.5", "24.25", " 22 "].map(rateIsGood)).toEqual([true, true, true, true, true, true, true]);
  expect(["", "60.01", "75", "-1", "12.345", "abc", "1e1", "100"].map(rateIsGood)).toEqual([
    false,
    false,
    false,
    false,
    false,
    false,
    false,
    false,
  ]);
});
