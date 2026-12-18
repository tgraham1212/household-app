// Requirements 13.26 to 13.28, and the Net worth half of 13.16: Assets › Net worth.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { NetWorth } from "../api/client";
import { netWorthSample } from "../fixtures/sample";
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

test("draws the held stretch dashed and names it when pointed at", () => {
  const chart = () => screen.getByRole("figure", { name: "Net worth at each month end" });
  const key = () => screen.getByRole("button", { name: "Some accounts held flat before their first known balance" });
  const box = () => document.getElementById(key().getAttribute("aria-controls") ?? "");
  const named = () =>
    within(box() as HTMLElement)
      .getAllByRole("listitem")
      .map((item) => item.textContent);

  // Savings held before 2025-12-15: dashed to then, marked, and named with its day.
  render(
    <NetWorthScreen
      netWorth={{
        ...netWorthSample,
        held: [{ name: "Rainy Day Savings", kind: "account", worked_out_from: "2025-12-15" }],
      }}
    />,
  );
  expect(chart().querySelectorAll(".recharts-area-curve[stroke-dasharray]")).toHaveLength(1);
  expect(chart().textContent).toContain("every balance known from 15 Dec 2025");
  expect(screen.queryByText(/is held at its earliest balance/)).toBeNull();
  expect(key().getAttribute("aria-expanded")).toBe("false");
  expect(box()?.hidden).toBe(true);
  fireEvent.focus(key());
  expect(key().getAttribute("aria-expanded")).toBe("true");
  expect(named()).toEqual(["Rainy Day Savings, before 15 Dec 2025"]);
  // Escape closes it; a press opens it, and another closes it.
  fireEvent.keyDown(key(), { key: "Escape" });
  expect(key().getAttribute("aria-expanded")).toBe("false");
  fireEvent.click(key());
  expect(key().getAttribute("aria-expanded")).toBe("true");
  fireEvent.click(key());
  expect(key().getAttribute("aria-expanded")).toBe("false");
  fireEvent.mouseEnter(key());
  expect(key().getAttribute("aria-expanded")).toBe("true");
  cleanup();

  // Eight held, the last before 2025-07-31: no sentences, one key, all 8 named.
  const eight = ["Everyday Checking", "Rainy Day Savings", "Brokerage Account", "Retirement Account", "Roth IRA", "Rollover IRA", "Health Savings", "Home Loan"];
  render(
    <NetWorthScreen
      netWorth={{
        ...netWorthSample,
        held: eight.map((name, index) => ({
          name,
          kind: name === "Home Loan" ? ("loan" as const) : ("account" as const),
          worked_out_from: index === 0 ? "2025-01-01" : index === 1 ? "2025-07-05" : "2025-07-31",
        })),
      }}
    />,
  );
  expect(chart().textContent).toContain("every balance known from 31 Jul 2025");
  expect(screen.queryByText(/is held at its earliest balance/)).toBeNull();
  fireEvent.focus(key());
  expect(named()).toHaveLength(8);
  expect(named()[0]).toBe("Everyday Checking, before 1 Jan 2025");
  cleanup();

  // One held throughout and one before 2025-07-31: dashed to 31 Jul only; "throughout".
  render(
    <NetWorthScreen
      netWorth={{
        ...netWorthSample,
        held: [
          { name: "Store Card", kind: "account", worked_out_from: null },
          { name: "Home Loan", kind: "loan", worked_out_from: "2025-07-31" },
        ],
      }}
    />,
  );
  expect(chart().textContent).toContain("every balance known from 31 Jul 2025");
  fireEvent.focus(key());
  expect(named()).toEqual(["Store Card, throughout", "Home Loan, before 31 Jul 2025"]);
  cleanup();

  // Nothing held: solid, no mark and no key.
  render(<NetWorthScreen netWorth={netWorthSample} />);
  expect(chart().querySelectorAll(".recharts-area-curve[stroke-dasharray]")).toHaveLength(0);
  expect(chart().textContent).not.toContain("every balance known");
  expect(screen.queryByRole("button", { name: /held flat/ })).toBeNull();
  cleanup();

  // A home with no index keeps its sentence, and draws no dash or key.
  render(
    <NetWorthScreen netWorth={{ ...netWorthSample, held: [{ name: "Cabin", kind: "property", worked_out_from: null }] }} />,
  );
  expect(screen.getByText("Cabin is at today's value throughout: its ZIP code has no index.")).toBeTruthy();
  expect(chart().querySelectorAll(".recharts-area-curve[stroke-dasharray]")).toHaveLength(0);
  expect(screen.queryByRole("button", { name: /held flat/ })).toBeNull();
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
