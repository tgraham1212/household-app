// Requirements 13.26 to 13.28, and the Net worth half of 13.16: Assets › Net worth.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { NetWorth } from "../api/client";
import { netWorthHeld, netWorthSample } from "../fixtures/sample";
import { NetWorthChoice, NetWorthScreen } from "./NetWorthScreen";

afterEach(cleanup);

const usd = (minor: number) => ({ minor, currency: "USD" });

/** Each figure's label with what is written under it. */
const figures = () =>
  Object.fromEntries(screen.getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]));

/** The labels along a chart's time axis. */
const timeTicks = (name: string) =>
  [...screen.getByRole("figure", { name }).querySelectorAll(".recharts-xAxis-tick-labels .recharts-cartesian-axis-tick-value")].map(
    (tick) => tick.textContent,
  );

/** The value axis of the net worth line, in dollars: "$450k" is 450,000. */
const valueTicks = () =>
  [
    ...screen
      .getByRole("figure", { name: "Net worth at each month end" })
      .querySelectorAll(".recharts-yAxis-tick-labels .recharts-cartesian-axis-tick-value"),
  ].map((tick) => {
    const text = (tick.textContent ?? "").replace(/[$,]/g, "").replace("−", "-");
    return text.endsWith("k") ? Number(text.slice(0, -1)) * 1000 : Number(text);
  });

test("shows the period at a glance", () => {
  // Two years is chosen when Net worth opens; 1Y, 2Y and All are offered.
  const onChange = vi.fn();
  render(<NetWorthChoice value="2Y" onChange={onChange} />);
  const periods = within(screen.getByRole("group", { name: "Period" })).getAllByRole("button");
  expect(periods.map((button) => button.textContent)).toEqual(["1Y", "2Y", "All"]);
  expect(screen.getByRole("button", { name: "2 years" }).getAttribute("aria-pressed")).toBe("true");
  fireEvent.click(screen.getByRole("button", { name: "All of it" }));
  expect(onChange).toHaveBeenCalledWith("All");
  cleanup();

  // Two years on 2026-12-13: the figures, a line and bars from January 2025 to December 2026,
  // and the table of each kind at 5 month ends.
  render(<NetWorthScreen netWorth={netWorthSample} />);
  const shown = figures();
  expect(Object.keys(shown)).toEqual(["Net worth", "Change, 2 years", "Saved", "Markets", "Home values"]);
  expect(shown["Net worth"]).toBe("$539k13 Dec 2026");
  expect(shown["Change, 2 years"]).toMatch(/^\+\$\d{2},\d{3}\+\d+\.\d% since Dec 24$/);
  expect(timeTicks("Net worth at each month end")[0]).toBe("Jan 25");
  expect(timeTicks("What moved net worth each month")[0]).toBe("Jan 25");
  expect(netWorthSample.month_ends.at(-1)?.on).toBe("2026-12-13");
  const moved = screen.getByRole("figure", { name: "What moved net worth each month" });
  expect(within(moved).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "Saved",
    "Markets",
    "Home values",
    "Net change",
  ]);

  const table = screen.getByRole("table", { name: "Each kind of asset and debt at month ends" });
  const headings = within(table).getAllByRole("columnheader").map((cell) => cell.textContent);
  expect(headings).toEqual(["", "Dec 24", "Jun 25", "Dec 25", "Jun 26", "13 Dec 2026", "Change"]);
  const rows = within(table).getAllByRole("rowheader").map((cell) => cell.textContent);
  expect(rows).toEqual(["Bank accounts", "Investments", "Home", "Credit cards", "Home Mortgage", "Net worth"]);
  const total = within(table).getAllByRole("row").at(-1);
  expect(total?.textContent).toContain("$539k");
  cleanup();

  // All: the line starts at the earliest month end the engine could work out.
  const all: NetWorth = {
    ...netWorthSample,
    period: "All",
    start: { on: "2023-05-31", net_worth: usd(38000000) },
    month_ends: [
      ...["2023-06-30", "2023-07-31", "2023-08-31"].map((on, step) => ({ on, net_worth: usd(38200000 + step * 300000) })),
      ...netWorthSample.month_ends,
    ],
  };
  render(<NetWorthScreen netWorth={all} />);
  expect(figures()["Change, all of it"]).toContain("since May 23");
  expect(timeTicks("Net worth at each month end")[0]).toBe("Jun 23");
});

test("starts the axis near the figures", () => {
  // Month ends from $419,000 to $520,000: the axis starts above 0, at or below
  // $419,000, and ends at or above $520,000.
  const values = [41900000, 43200000, 45600000, 48400000, 50500000, 52000000];
  const days = ["2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30", "2026-12-13"];
  render(
    <NetWorthScreen
      netWorth={{ ...netWorthSample, month_ends: days.map((on, at) => ({ on, net_worth: usd(values[at]) })) }}
    />,
  );
  const ticks = valueTicks();
  expect(ticks[0]).toBeGreaterThan(0);
  expect(ticks[0]).toBeGreaterThan(300000);
  expect(ticks[0]).toBeLessThanOrEqual(419000);
  expect(ticks.at(-1)).toBeGreaterThanOrEqual(520000);
});

test("names the parts held at an earliest balance", () => {
  // A savings account held at its earliest balance before 2025-12-15.
  render(
    <NetWorthScreen
      netWorth={{
        ...netWorthSample,
        held: [{ name: "Rainy Day Savings", kind: "account", worked_out_from: "2025-12-15" }],
      }}
    />,
  );
  const held = screen.getByRole("list", { name: "Held at an earliest figure" });
  expect(held.textContent).toBe(
    "Rainy Day Savings is held at its earliest balance before 15 Dec 2025, and worked out from then.",
  );
  cleanup();

  // A card held throughout, and a property with no index, are named too.
  render(
    <NetWorthScreen
      netWorth={{
        ...netWorthHeld,
        held: [
          { name: "Store Card", kind: "account", worked_out_from: null },
          { name: "Cabin", kind: "property", worked_out_from: null },
        ],
      }}
    />,
  );
  expect(
    within(screen.getByRole("list", { name: "Held at an earliest figure" }))
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual([
    "Store Card is held at its earliest balance throughout.",
    "Cabin is at today's value throughout: its ZIP code has no index.",
  ]);
  cleanup();

  // With nothing held, nothing is named.
  render(<NetWorthScreen netWorth={netWorthSample} />);
  expect(screen.queryByRole("list", { name: "Held at an earliest figure" })).toBeNull();
});

test("names Zillow as the source", () => {
  // A home value follows Zillow's index: the credit is shown.
  render(<NetWorthScreen netWorth={netWorthSample} />);
  expect(screen.getByText("Home values: Zillow")).toBeTruthy();
  cleanup();

  // No property has an index: no credit.
  render(<NetWorthScreen netWorth={{ ...netWorthSample, zillow: false }} />);
  expect(screen.queryByText("Home values: Zillow")).toBeNull();
});

// chart-fixes (#34): written in the build; named by requirement 13.28.
test.todo("draws the held stretch dashed and names it when pointed at");
