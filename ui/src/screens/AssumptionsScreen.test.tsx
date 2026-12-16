// Requirements 12.41 and 14.19: Settings › Assumptions holds the tax rates and the projections' assumptions.

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Refusal } from "../api/client";
import { assumptions, assumptionsChanged } from "../fixtures/projections";
import { taxRates } from "../fixtures/sample";
import { AssumptionsScreen, percentIsGood, rateIsGood } from "./AssumptionsScreen";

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

test("holds the projections' assumptions", async () => {
  const onSave = vi.fn(() => Promise.resolve());
  const onSaveAssumptions = vi.fn(() => Promise.resolve());
  const onDefaults = vi.fn(() => Promise.resolve());
  const props = { rates: taxRates, onSave, onSaveAssumptions, onDefaults };
  render(<AssumptionsScreen {...props} assumptions={assumptions} />);

  // 4.5, 7.5 and 9.5, raises of 3.5, inflation of 2.5, and money left over stays in cash.
  expect(["Low, % a year", "Expected, % a year", "High, % a year", "Income raises, % a year", "Inflation, % a year"].map((name) => field(name).value)).toEqual([
    "4.5",
    "7.5",
    "9.5",
    "3.5",
    "2.5",
  ]);
  expect(field("Money left over").value).toBe("Stays in cash");
  const save = screen.getByRole("button", { name: "Save" }) as HTMLButtonElement;
  expect(save.disabled).toBe(true);
  expect((screen.getByRole("button", { name: "Put back the defaults" }) as HTMLButtonElement).disabled).toBe(true);

  // The expected return of 6.5 and money to investments are sent, whole, with the rest as it was.
  fireEvent.change(field("Expected, % a year"), { target: { value: "6.5" } });
  fireEvent.change(field("Money left over"), { target: { value: "Goes to investments" } });
  fireEvent.click(save);
  expect(onSaveAssumptions).toHaveBeenLastCalledWith({
    return_low: "4.5",
    return_expected: "6.5",
    return_high: "9.5",
    raise: "3.5",
    inflation: "2.5",
    left_over: "investments",
  });
  expect(onSave).not.toHaveBeenCalled();
  await waitFor(() => expect(save.disabled).toBe(false));

  // A value outside its range, or with 3 decimal places, is refused here and the field says why.
  fireEvent.change(field("Inflation, % a year"), { target: { value: "21" } });
  fireEvent.change(field("Income raises, % a year"), { target: { value: "-10.5" } });
  fireEvent.change(field("High, % a year"), { target: { value: "9.555" } });
  fireEvent.click(save);
  expect(onSaveAssumptions).toHaveBeenCalledTimes(1);
  expect(field("Inflation, % a year").getAttribute("aria-invalid")).toBe("true");
  expect(field("Income raises, % a year").getAttribute("aria-invalid")).toBe("true");
  expect(field("High, % a year").getAttribute("aria-invalid")).toBe("true");
  expect(screen.getByText("Must be from 0 to 20, to 2 decimal places.")).toBeTruthy();
  expect(screen.getByText("Must be from -10 to 20, to 2 decimal places.")).toBeTruthy();
  expect(screen.getByText("Must be from -20 to 30, to 2 decimal places.")).toBeTruthy();
  cleanup();

  // The engine's refusal (the low return above the expected) is shown in its words.
  const refusing = vi.fn(() => Promise.reject(new Refusal(400, "The low return must not be above the expected return.")));
  render(<AssumptionsScreen {...props} onSaveAssumptions={refusing} assumptions={assumptions} />);
  fireEvent.change(field("Low, % a year"), { target: { value: "8" } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  await screen.findByText("The low return must not be above the expected return.");
  cleanup();

  // Values kept away from the defaults can be put back.
  render(<AssumptionsScreen {...props} assumptions={assumptionsChanged} />);
  expect(field("Expected, % a year").value).toBe("6.75");
  expect(field("Money left over").value).toBe("Goes to investments");
  fireEvent.click(screen.getByRole("button", { name: "Put back the defaults" }));
  expect(onDefaults).toHaveBeenCalledTimes(1);
});

test("a percent is within its range to 2 decimal places", () => {
  expect(["-20", "30", "0", "7.5", "29.99", " 4.25 "].map((text) => percentIsGood(text, -20, 30))).toEqual([true, true, true, true, true, true]);
  expect(["-20.01", "30.01", "", "1.234", "abc", "-", "100"].map((text) => percentIsGood(text, -20, 30))).toEqual([
    false,
    false,
    false,
    false,
    false,
    false,
    false,
  ]);
  expect([percentIsGood("-0.5", 0, 20), percentIsGood("20", 0, 20), percentIsGood("20.5", 0, 20)]).toEqual([false, true, false]);
});
