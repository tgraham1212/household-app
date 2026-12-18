// Requirements 12.37 to 12.40: Investments › Trades.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { afterEach, expect, test, vi } from "vitest";

import type { TradesNarrowing } from "../api/client";

import { tradesSample, tradesView } from "../fixtures/sample";
import { TRADES_UNNARROWED, TradesChoice, TradesScreen } from "./TradesScreen";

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

// Requirements 12.55 to 12.58: search, the Gain choice, sorting and the count. The screen is
// drawn as SignedIn draws it: the engine's answer for the search and gain, the screen's own sort.
function Kept({ start = TRADES_UNNARROWED, onNarrow }: { start?: TradesNarrowing; onNarrow?: () => void }) {
  const [narrow, setNarrow] = useState(start);
  const trades = tradesView("all", "any", "last-2-years", narrow);
  return (
    <>
      <TradesChoice
        trades={trades}
        accounts="all"
        term="any"
        sold="last-2-years"
        onAccounts={() => {}}
        onTerm={() => {}}
        onSold={() => {}}
        narrow={narrow}
        onNarrow={(next) => {
          onNarrow?.();
          setNarrow(next);
        }}
      />
      <TradesScreen trades={trades} narrow={narrow} onNarrow={setNarrow} />
    </>
  );
}

/** The first cell of each trade sold, then the Total row's. */
const symbols = () =>
  within(screen.getByRole("table", { name: "Each trade sold, newest first" }))
    .getAllByRole("row")
    .slice(1)
    .map((row) => row.querySelector("th")?.textContent);
const heading = (name: string) => screen.getByRole("button", { name: new RegExp(`^${name}(,|$)`) });

test("searches symbols, names and accounts", () => {
  // The search box sits in the views row, after Sold, and tells what was typed on Enter.
  const onNarrow = vi.fn();
  render(
    <TradesChoice
      trades={tradesSample}
      accounts="all"
      term="any"
      sold="last-2-years"
      onAccounts={() => {}}
      onTerm={() => {}}
      onSold={() => {}}
      narrow={TRADES_UNNARROWED}
      onNarrow={onNarrow}
    />,
  );
  const box = screen.getByRole("searchbox", { name: "Search trades" }) as HTMLInputElement;
  expect(box.placeholder).toBe("Search symbols, names and accounts");
  expect(screen.getByRole("combobox", { name: "Sold" }).compareDocumentPosition(box) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  fireEvent.change(box, { target: { value: " aapl " } });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(onNarrow).toHaveBeenCalledWith({ ...TRADES_UNNARROWED, q: "aapl" });
  cleanup();

  // A symbol: the two AAPL lots, in the figures, the chart, By group and the list.
  render(<Kept />);
  fireEvent.change(screen.getByRole("searchbox", { name: "Search trades" }), { target: { value: "aapl" } });
  fireEvent.keyDown(screen.getByRole("searchbox", { name: "Search trades" }), { key: "Enter" });
  expect(symbols()).toEqual(["AAPL", "AAPL", "Total"]);
  expect(figures()["Gain from trades"]).toBe("+$4902 trades");
  const chart = screen.getByRole("figure", { name: "Each trade by time held and return" });
  expect([...chart.querySelectorAll("[data-trade]")].map((dot) => dot.getAttribute("data-trade"))).toEqual(["AAPL", "AAPL"]);
  expect(rows("Trades by term and by kind of account").at(-1)).toMatch(/^All trades2/);
  // The tax tables stay whole (design Decision 4).
  expect(rows("Estimated tax by year sold")).toEqual(["2026+$500+$1,226$3807", "2025−$376$0−$102 saved2"]);
  cleanup();

  // A name, and an account.
  render(<Kept start={{ ...TRADES_UNNARROWED, q: "coca" }} />);
  expect(symbols()).toEqual(["KO", "Total"]);
  cleanup();
  render(<Kept start={{ ...TRADES_UNNARROWED, q: "roth" }} />);
  expect(symbols()).toEqual(["META", "XOM", "Total"]);
  cleanup();

  // Nothing matches: the list says so, and the screen still draws.
  render(<Kept start={{ ...TRADES_UNNARROWED, q: "zzz" }} />);
  expect(screen.getAllByText("No trades match.").length).toBeGreaterThan(0);
  expect(screen.getByRole("heading", { name: "Taxes on trades" })).toBeTruthy();
});

test("filters gains or losses", () => {
  render(<Kept />);
  expect(heading("Gain").getAttribute("aria-label")).toBe("Gain");
  fireEvent.click(heading("Gain"));
  const menu = screen.getByRole("dialog", { name: "Gain" });
  expect(within(menu).getAllByRole("radio").map((radio) => radio.textContent)).toEqual([
    "Gains",
    "Losses",
    "Any",
    "Largest gain first",
    "Largest loss first",
  ]);
  expect(within(menu).getByRole("radio", { name: "Any" }).getAttribute("aria-checked")).toBe("true");

  // Losses: 5 of the 14 trades, "Sold with a gain" reads 0 of 5, and the heading says it filters.
  fireEvent.click(within(menu).getByRole("radio", { name: "Losses" }));
  expect(screen.queryByRole("dialog", { name: "Gain" })).toBeNull();
  expect(heading("Gain").getAttribute("aria-label")).toBe("Gain, filtered");
  expect(symbols()).toEqual(["T", "BA", "DIS", "NKE", "INTC", "Total"]);
  expect(figures()["Sold with a gain"]).toMatch(/^0 of 5/);
  expect(heading("Gain, filtered").closest("th")!.getAttribute("aria-sort")).toBeNull();

  // Gains.
  fireEvent.click(heading("Gain, filtered"));
  fireEvent.click(screen.getByRole("radio", { name: "Gains" }));
  expect(symbols()).toHaveLength(10);
  expect(figures()["Sold with a gain"]).toMatch(/^9 of 9/);

  // Clear puts Any back, and a sort by gain back to newest sold first; another sort stays.
  fireEvent.click(heading("Gain, filtered"));
  fireEvent.click(screen.getByRole("radio", { name: "Largest loss first" }));
  fireEvent.click(heading("Gain"));
  fireEvent.click(screen.getByRole("button", { name: "Clear" }));
  expect(heading("Gain").getAttribute("aria-label")).toBe("Gain");
  expect(symbols()[0]).toBe("AAPL");
  expect(symbols()).toHaveLength(15);
  fireEvent.click(heading("Symbol"));
  fireEvent.click(heading("Gain"));
  fireEvent.click(screen.getByRole("radio", { name: "Losses" }));
  fireEvent.click(heading("Gain, filtered"));
  fireEvent.click(screen.getByRole("button", { name: "Clear" }));
  expect(heading("Symbol, sorted ascending")).toBeTruthy();
});

test("sorts by any heading", () => {
  render(<Kept />);
  const table = () => screen.getByRole("table", { name: "Each trade sold, newest first" });
  const sortedCell = () =>
    within(table())
      .getAllByRole("columnheader")
      .filter((cell) => cell.getAttribute("aria-sort"))
      .map((cell) => `${cell.textContent} ${cell.getAttribute("aria-sort")}`);
  // Newest sold first to begin with.
  expect(sortedCell()).toEqual(["Sold↓ descending"]);
  expect(symbols().slice(0, 4)).toEqual(["AAPL", "AAPL", "NFSCV", "META"]);

  // Symbol runs A to Z, the second choice turns it around; the two AAPL lots stay newest sold first.
  fireEvent.click(heading("Symbol"));
  expect(sortedCell()).toEqual(["Symbol↑ ascending"]);
  expect(symbols()).toEqual(["AAPL", "AAPL", "AMZN", "BA", "DIS", "INTC", "KO", "META", "NFSCV", "NKE", "NVDA", "PYPL", "T", "XOM", "Total"]);
  fireEvent.click(heading("Symbol, sorted ascending"));
  expect(symbols().slice(0, 3)).toEqual(["XOM", "T", "PYPL"]);
  expect(sortedCell()).toEqual(["Symbol↓ descending"]);

  // A number starts with the largest, and the first date with the newest.
  fireEvent.click(heading("Paid"));
  expect(sortedCell()).toEqual(["Paid↓ descending"]);
  expect(symbols()[0]).toBe("AMZN"); // $4,300 paid
  fireEvent.click(heading("Bought"));
  expect(symbols()[0]).toBe("AAPL"); // 2 Mar 2026 is the latest buy
  expect(sortedCell()).toEqual(["Bought↓ descending"]);
  fireEvent.click(heading("Bought, sorted descending"));
  expect(symbols()[0]).toBe("KO"); // 20 Dec 2024 is the earliest
  fireEvent.click(heading("Account"));
  expect(rows("Each trade sold, newest first")[0]).toMatch(/Brokerage/);
  fireEvent.click(heading("Term"));
  expect(sortedCell()).toEqual(["Term↑ ascending"]);

  // Largest loss first, from the Gain menu: INTC lost $640 and the Gain heading shows its arrow.
  fireEvent.click(heading("Gain"));
  fireEvent.click(screen.getByRole("radio", { name: "Largest loss first" }));
  expect(symbols()[0]).toBe("INTC");
  expect(sortedCell()).toEqual(["Gain↑ ascending"]);
  fireEvent.click(heading("Gain, sorted ascending"));
  expect(screen.getByRole("dialog", { name: "Gain" })).toBeTruthy();
  fireEvent.click(screen.getByRole("radio", { name: "Largest gain first" }));
  expect(symbols()[0]).toBe("AMZN");
  expect(sortedCell()).toEqual(["Gain↓ descending"]);
  cleanup();

  // The figures, the chart and By group do not move with a sort.
  render(<TradesScreen trades={tradesSample} narrow={{ ...TRADES_UNNARROWED, sort: "paid", order: "asc" }} onNarrow={() => {}} />);
  expect(figures()).toMatchObject({ "Gain from trades": "+$2,50814 trades" });
  cleanup();

  // A trade with no cost sorts last, either way.
  const noCost = {
    ...tradesSample,
    trades: tradesSample.trades.map((trade, at) =>
      at === 0 ? { ...trade, paid: null, gain: null, return: null } : trade,
    ),
  };
  for (const order of ["asc", "desc"] as const) {
    render(<TradesScreen trades={noCost} narrow={{ ...TRADES_UNNARROWED, sort: "paid", order }} onNarrow={() => {}} />);
    expect(symbols().at(-2)).toBe("AAPL");
    cleanup();
  }
});

test("shows how many match and clears them", () => {
  render(<Kept />);
  // Nothing set: no count and no Clear all.
  expect(screen.queryByRole("button", { name: "Clear all" })).toBeNull();
  const title = () => screen.getByRole("region", { name: "Trades sold" });
  expect(title().textContent).not.toMatch(/ of 14/);
  const count = () => title().querySelector("[class*=count]")?.textContent;

  // A search and Losses: 3 of the 14 trades the choices hold.
  const box = screen.getByRole("searchbox", { name: "Search trades" }) as HTMLInputElement;
  fireEvent.change(box, { target: { value: "brokerage" } });
  fireEvent.keyDown(box, { key: "Enter" });
  fireEvent.click(heading("Gain"));
  fireEvent.click(screen.getByRole("radio", { name: "Losses" }));
  expect(count()).toBe("3 of 14Clear all");
  expect(within(title()).getByRole("button", { name: "Clear all" })).toBeTruthy();

  // Only a sort is set: the count shows too.
  fireEvent.click(screen.getByRole("button", { name: "Clear all" }));
  expect(screen.queryByRole("button", { name: "Clear all" })).toBeNull();
  fireEvent.click(heading("Symbol"));
  expect(count()).toBe("14 of 14Clear all");

  // Clear all: the box is empty, Any is chosen, newest sold first, and the count is gone.
  fireEvent.change(box, { target: { value: "intc" } });
  fireEvent.keyDown(box, { key: "Enter" });
  fireEvent.click(heading("Gain"));
  fireEvent.click(screen.getByRole("radio", { name: "Losses" }));
  fireEvent.click(screen.getByRole("button", { name: "Clear all" }));
  expect(box.value).toBe("");
  expect(heading("Gain").getAttribute("aria-label")).toBe("Gain");
  expect(heading("Sold, sorted descending")).toBeTruthy();
  expect(symbols()).toHaveLength(15);
  expect(count()).toBeUndefined();
});
