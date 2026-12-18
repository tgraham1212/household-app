// Requirement 11.20: recurring items grouped by how often they come.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { recurring, recurringSorted } from "../fixtures/sample";
import { formatMoney } from "../format/money";
import { RecurringScreen } from "./RecurringScreen";

afterEach(cleanup);

test("groups items by how often they come", () => {
  const onMark = vi.fn();
  const { rerender } = render(<RecurringScreen recurring={recurring} onMark={onMark} />);

  // The money in and out a month, as the engine counted it.
  const { in_a_month: moneyIn, out_a_month: moneyOut } = recurring;
  expect(screen.getAllByRole("definition").map((figure) => figure.textContent)).toEqual([
    `+${formatMoney(moneyIn.minor, "USD")}`,
    formatMoney(-moneyOut.minor, "USD"),
    formatMoney(moneyIn.minor - moneyOut.minor, "USD"),
  ]);

  // The rhythms, in order, each with its items.
  expect(screen.getAllByRole("heading", { level: 3 }).map((heading) => heading.textContent)).toEqual([
    "Every week",
    "Twice a month",
    "Every month",
    "Every three months",
  ]);
  const monthly = screen.getByRole("table", { name: "Recurring every month" });
  const power = within(monthly).getByRole("rowheader", { name: "City Power & Light" }).closest("tr");
  expect(power?.textContent).toBe(
    "City Power & LightUtilitiesElectricityEveryday Checkingabout −$112.4020 Nov12 Jan−$1,348.80",
  );

  // Vendors wait to be sorted: a "To sort (2)" list, each with Recurring and One-time.
  expect(screen.getByRole("heading", { name: "To sort (2)" })).toBeTruthy();
  const toSort = screen.getByRole("table", { name: "Vendors to sort as recurring or one-time" });
  const [pantry, fuel] = within(toSort).getAllByRole("row").slice(1);
  expect(pantry.textContent).toContain("About every week");
  fireEvent.click(within(pantry).getByRole("button", { name: "Recurring" }));
  fireEvent.click(within(fuel).getByRole("button", { name: "One-time" }));
  expect(onMark.mock.calls).toEqual([
    ["Corner Pantry", "recurring"],
    ["Northwind Fuel", "one_time"],
  ]);

  // A transfer: "not counted" in place of its amount over a year.
  const transfer = within(monthly).getByRole("rowheader", { name: "Transfer to Rainy Day Savings" }).closest("tr");
  expect(transfer?.lastElementChild?.textContent).toBe("not counted");

  // Nothing to sort: no to-sort list.
  rerender(<RecurringScreen recurring={recurringSorted} onMark={onMark} />);
  expect(screen.queryByRole("heading", { name: /To sort/ })).toBeNull();
  expect(screen.queryByRole("button", { name: "Recurring" })).toBeNull();
});

// Placeholders for tests that the fuller-views change's requirements name; the build writes them.
test.todo("shows what comes in, goes out and is due soon");
test.todo("draws each item's due days over 12 months");
test.todo("charts the bills ahead by month");
