// Requirements 12.37 to 12.40: Investments › Trades.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { tradesSample, tradesView } from "../fixtures/sample";
import { TradesChoice, TradesScreen } from "./TradesScreen";

afterEach(cleanup);

/** Each figure's label with what is written under it. */
const figures = () =>
  Object.fromEntries(screen.getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]));

/** A table's rows as text, the heading row left out. */
const rows = (name: string) =>
  within(screen.getByRole("table", { name }))
    .getAllByRole("row")
    .slice(1)
    .map((row) => row.textContent);

test("shows the figures for the trades chosen", () => {
  // All accounts, any term and the last 2 years are chosen when Trades opens.
  const onAccounts = vi.fn();
  const onTerm = vi.fn();
  const onSold = vi.fn();
  render(
    <TradesChoice
      trades={tradesSample}
      accounts="all"
      term="any"
      sold="last-2-years"
      onAccounts={onAccounts}
      onTerm={onTerm}
      onSold={onSold}
    />,
  );
  const terms = within(screen.getByRole("group", { name: "Term" })).getAllByRole("button");
  expect(terms.map((button) => button.textContent)).toEqual(["Any term", "Long term", "Short term"]);
  const sold = screen.getByRole("combobox", { name: "Sold" }) as HTMLSelectElement;
  expect([...sold.options].map((option) => option.textContent)).toEqual(["Last 2 years", "2026", "2025"]);
  fireEvent.click(screen.getByRole("button", { name: "Brokerage accounts" }));
  fireEvent.click(screen.getByRole("button", { name: "Long term" }));
  fireEvent.change(sold, { target: { value: "2025" } });
  expect(onAccounts).toHaveBeenCalledWith("brokerage");
  expect(onTerm).toHaveBeenCalledWith("long");
  expect(onSold).toHaveBeenCalledWith("2025");
  cleanup();

  // 14 trades, 9 with a gain: 9 average +18.0% and 5 average −14.3%; 317 days held on average.
  render(<TradesScreen trades={tradesSample} />);
  expect(figures()).toMatchObject({
    "Gain from trades": "+$2,50814 trades",
    "Sold with a gain": "9 of 1464%",
    "Average gain / loss": "+18.0% / −14.3%per trade",
    "Average held": "10 mobuy to sell",
    "Taxable gain": "+$1,350$1,226 long, $124 short",
  });
  cleanup();

  // Brokerage and Long term: 3 trades, in the figures, the chart and the list.
  render(<TradesScreen trades={tradesView("brokerage", "long")} />);
  expect(figures()).toMatchObject({
    "Gain from trades": "+$1,2263 trades",
    "Sold with a gain": "3 of 3100%",
    "Average gain / loss": "+18.5% / noneper trade",
    "Average held": "1.5 yrbuy to sell",
    "Taxable gain": "+$1,226$1,226 long, $0 short",
  });
  const chart = screen.getByRole("figure", { name: "Each trade by time held and return" });
  expect([...chart.querySelectorAll("[data-trade]")].map((dot) => dot.getAttribute("data-trade"))).toEqual([
    "AAPL",
    "NFSCV",
    "KO",
  ]);
  expect(rows("Each trade sold, newest first")).toHaveLength(4);
});

test("draws each trade as a dot", () => {
  render(<TradesScreen trades={tradesSample} />);
  const chart = screen.getByRole("figure", { name: "Each trade by time held and return" });
  const dots = [...chart.querySelectorAll("[data-trade]")];
  expect(dots).toHaveLength(14);
  expect(
    within(chart)
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual(["Brokerage", "Retirement"]);
  const nvda = dots.find((dot) => dot.getAttribute("data-trade") === "NVDA");
  expect(nvda?.querySelector("title")?.textContent).toBe("NVDA, Brokerage, +33.9% return, held 181 days, +$999 gain");
  expect(chart.textContent).toContain("short term | long term");
});

test("shows taxes, lots soon long term and groups", () => {
  // 2026's Brokerage trades gained $500 short term and $1,226 long term, at 27% and 20%.
  render(<TradesScreen trades={tradesSample} />);
  expect(figures()).toMatchObject({
    "Estimated tax, 2026": "$380",
    "Short term": "$500 at 27%",
    "Long term": "$1,226 at 20%",
  });
  // 2025's net loss of $376 came off income, saving $102 at 27%.
  expect(rows("Estimated tax by year sold")).toEqual(["2026+$500+$1,226$3807", "2025−$376$0−$102 saved2"]);
  expect(rows("Lots that become long term in the next 90 days")).toEqual([
    "NFINX21 Jan 2027+$180$49$36",
    "MSFT4 Feb 2027+$421$114$84",
  ]);
  // Retirement trades fall into short or long term by the time held, like the rest.
  expect(rows("Trades by term and by kind of account")).toEqual([
    "Short term94−$343−1.0%7 mo",
    "Long term55+$2,851+19.8%1.4 yr",
    "Brokerage96+$1,350+7.9%10 mo",
    "Retirement53+$1,158+3.8%11 mo",
    "All trades149+$2,508+6.4%10 mo",
  ]);
  cleanup();

  render(<TradesScreen trades={{ ...tradesSample, soon: [] }} />);
  expect(screen.getByText("None in the next 90 days.")).toBeTruthy();
});

test("lists each trade sold", () => {
  render(<TradesScreen trades={tradesSample} />);
  const list = rows("Each trade sold, newest first");
  expect(list).toHaveLength(15);
  // The AAPL sale of 20 Nov 2026 used 2 lots: a row for each, with its own buy day and term.
  expect(list.slice(0, 2)).toEqual([
    "AAPLBrokerage …330610 Jan 202520 Nov 20261.9 yr10$1,920$2,290+$370+19.3%long",
    "AAPLBrokerage …33062 Mar 202620 Nov 20269 mo5$1,025$1,145+$120+11.7%short",
  ]);
  // A Retirement trade's term reads "no tax".
  expect(list[3]).toBe("METARoth IRA …221011 Feb 202520 Aug 20261.5 yr5$2,950$3,510+$560+19.0%no tax");
  expect(list[14]).toBe("Total$36,272$38,780+$2,508");
});

// Planned by the search-and-filters change (#29, #52), written when it is built.
test.todo("searches symbols, names and accounts");
test.todo("filters gains or losses");
test.todo("sorts by any heading");
test.todo("shows how many match and clears them");
