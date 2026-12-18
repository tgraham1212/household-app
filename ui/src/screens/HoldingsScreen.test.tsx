// Requirements 10.15 and 12.30 to 12.32: Investments › Holdings.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { HoldingRow, Holdings } from "../api/client";
import { brokerage, holdingOpened, holdingsView, investmentHoldings, rollover } from "../fixtures/sample";
import { addDecimals, HoldingsChoice, HoldingsScreen } from "./HoldingsScreen";

afterEach(cleanup);

const usd = (minor: number) => ({ minor, currency: "USD" });

function holding(id: number, symbol: string | null, name: string, shares: string, value: number, paid: number, accounts = [brokerage]): HoldingRow {
  return {
    security_id: id,
    symbol,
    name,
    shares,
    price: "10",
    value: usd(value),
    paid: usd(paid),
    gain: usd(value - paid),
    gain_ratio: Math.round(((value - paid) * 1000) / paid) / 10,
    lots_without_cost: 0,
    change: usd(0),
    accounts,
    line: [],
    kind: "funds",
  };
}

/** Rows as the engine sends them, with the figures over them. */
function holdingsOf(rows: HoldingRow[]): Holdings {
  const value = rows.reduce((sum, row) => sum + row.value!.minor, 0);
  const paid = rows.reduce((sum, row) => sum + row.paid!.minor, 0);
  return {
    ...holdingsView,
    rows,
    figures: {
      ...holdingsView.figures,
      value: usd(value),
      paid: usd(paid),
      gain: usd(value - paid),
      gain_ratio: 10,
      change: usd(0),
      cash: usd(0),
    },
  };
}

const bodyRows = () => within(screen.getByRole("table")).getAllByRole("row").slice(1);

test("lists each holding rolled up across accounts", () => {
  // 3 positions in Brokerage and 2 in the Rollover IRA, one of the 2 in the same security as one of the 3.
  render(
    <HoldingsScreen
      holdings={holdingsOf([
        holding(1, "NFTSX", "Northfield Total Stock Index", "500", 8421000, 6000000, [rollover, brokerage]),
        holding(2, "AAPL", "Apple", "100", 2315000, 1800000),
        holding(3, "NFBND", "Northfield Bond Index", "1500", 1629000, 1700000, [rollover]),
        holding(4, "COST", "Costco", "8", 728440, 590000),
      ])}
    />,
  );

  const rows = bodyRows();
  expect(rows).toHaveLength(4 + 1);
  expect(rows[0].textContent).toBe(
    "NFTSXNorthfield Total Stock IndexRollover IRA, Brokerage500$10.00$84,210+$24,210+40.4%64%",
  );
  expect(rows[4].textContent).toContain("Total");
  expect(rows[4].textContent).toContain("$130,934");

  // A security without a symbol shows its name, and "not given" for the symbol.
  cleanup();
  render(<HoldingsScreen holdings={holdingsOf([holding(7, null, "Stable Value Fund", "300", 300000, 300000)])} />);
  expect(bodyRows()[0].textContent?.startsWith("not givenStable Value Fund")).toBe(true);
});

test("shows the totals across the top", () => {
  // Six holdings in three accounts worth $262,140.00, $141,472.80 of it NFTSX, on $214,600.00 paid.
  render(<HoldingsScreen holdings={holdingsView} />);

  const figures = Object.fromEntries(
    screen.getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]),
  );
  expect(figures).toEqual({
    Value: "$262,1406 holdings in 3 accounts",
    Gain: "+$47,540on $214,600 paid",
    Today: "+$1,220+0.5%",
    Largest: "NFTSX54% of the total",
  });
});

test("an opened holding shows its lots and price", () => {
  // Apple, held in Brokerage and the Rollover IRA.
  const onOpen = vi.fn();
  render(<HoldingsScreen holdings={holdingsView} openedId={2} opened={holdingOpened} onOpen={onOpen} />);

  const button = screen.getByRole("button", { name: "Close AAPL" });
  expect(button.getAttribute("aria-expanded")).toBe("true");
  expect(screen.getByRole("button", { name: "Open NFTSX" }).getAttribute("aria-expanded")).toBe("false");

  const facts = screen
    .getAllByRole("term")
    .slice(4)
    .map((term) => `${term.textContent} ${term.nextElementSibling?.textContent}`);
  expect(facts).toEqual(["Average paid $162.00", "Short-term gain +$322", "Long-term gain +$7,582", "No-tax gain +$2,521"]);

  // The price over 24 months, with a mark at each of the 3 buys.
  const chart = screen.getByRole("figure", { name: "AAPL over 24 months" });
  expect(chart.querySelectorAll("[data-buy]")).toHaveLength(3);

  // The lots under each account's name: Brokerage's taxed by term, the IRA's no tax.
  const lots = within(screen.getByRole("table", { name: "Lots of AAPL by account" }))
    .getAllByRole("row")
    .slice(1)
    .map((row) => row.textContent);
  expect(lots).toEqual([
    "Brokerage …3306120$19,876$27,780+$7,904",
    "before 16 Dec 202460$134.00$13,890+$5,850long",
    "18 Feb 202540$188.20$9,260+$1,732long",
    "9 Sep 202620$215.40$4,630+$322short",
    "Rollover IRA …884230$4,424$6,945+$2,521",
    "4 Apr 202530$147.47$6,945+$2,521no tax",
  ]);

  fireEvent.click(button);
  expect(onOpen).toHaveBeenCalledWith(null);
  fireEvent.click(screen.getByRole("button", { name: "Open NFTSX" }));
  expect(onOpen).toHaveBeenLastCalledWith(1);
});

test("a click anywhere in a holding's row opens it, once", () => {
  const onOpen = vi.fn();
  render(<HoldingsScreen holdings={holdingsView} openedId={2} opened={holdingOpened} onOpen={onOpen} />);

  // The Share figure is far from the symbol button.
  const row = screen.getByRole("button", { name: "Open NFTSX" }).closest("tr")!;
  fireEvent.click(row.lastElementChild!);
  expect(onOpen).toHaveBeenCalledTimes(1);
  expect(onOpen).toHaveBeenLastCalledWith(1);

  // A click on the button itself still counts once, not twice.
  onOpen.mockClear();
  fireEvent.click(screen.getByRole("button", { name: "Open NFTSX" }));
  expect(onOpen).toHaveBeenCalledTimes(1);

  // A click on the opened holding's row closes it.
  onOpen.mockClear();
  fireEvent.click(screen.getByRole("button", { name: "Close AAPL" }).closest("tr")!.lastElementChild!);
  expect(onOpen).toHaveBeenCalledWith(null);
});

test("filters by account type and groups by account", () => {
  // The views row: All, Retirement or Brokerage, and By holding or By account.
  const onAccounts = vi.fn();
  const onBy = vi.fn();
  render(<HoldingsChoice accounts="all" by="holding" onAccounts={onAccounts} onBy={onBy} />);
  expect(screen.getByRole("button", { name: "All accounts" }).getAttribute("aria-pressed")).toBe("true");
  expect(screen.getByRole("button", { name: "By holding" }).getAttribute("aria-pressed")).toBe("true");
  fireEvent.click(screen.getByRole("button", { name: "Brokerage accounts" }));
  fireEvent.click(screen.getByRole("button", { name: "By account" }));
  expect(onAccounts).toHaveBeenCalledWith("brokerage");
  expect(onBy).toHaveBeenCalledWith("account");
  cleanup();

  // Brokerage only: its holdings alone, and every figure covers those alone.
  const brokerageOnly = investmentHoldings("brokerage");
  render(<HoldingsScreen holdings={brokerageOnly} />);
  expect(bodyRows().map((row) => row.querySelector("th")?.textContent)).toEqual([
    "NFTSX",
    "AAPL",
    "MSFT",
    "NFINX",
    "COST",
    "Total",
  ]);
  expect(bodyRows().every((row) => !row.textContent?.includes("IRA"))).toBe(true);
  const value = screen.getAllByRole("term")[0].nextElementSibling?.textContent;
  expect(brokerageOnly.figures.value.minor).toBe(12833540);
  expect(value).toBe("$128,3355 holdings in 1 account");
  cleanup();

  // By account: each account a group with its own holdings and total; Apple once under each holder.
  const grouped = investmentHoldings("all", "account");
  render(<HoldingsScreen holdings={grouped} />);
  const groups = screen.getAllByRole("rowheader").filter((cell) => cell.getAttribute("scope") === "rowgroup");
  expect(groups.map((cell) => cell.textContent)).toEqual(["Rollover IRA …8842", "Roth IRA …2210", "Brokerage …3306"]);
  const apple = bodyRows().filter((row) => row.textContent?.includes("Apple"));
  expect(apple).toHaveLength(2);
  expect(screen.queryByRole("button", { name: /Open/ })).toBeNull();
});

test("shares are added exactly", () => {
  // Added as numbers, decimal shares can show a rounding error such as 203.33999999999997.
  expect(addDecimals(["160", "2.73", "2.836"])).toBe("165.566");
  expect(addDecimals(["0.1", "0.2"])).toBe("0.3");
  expect(addDecimals(["-1.5", "0.25"])).toBe("-1.25");
  expect(addDecimals([])).toBe("0");
});

// Placeholders for tests that the fuller-views change's requirements name; the build writes them.
test.todo("draws each holding's price over 2 years");
test.todo("charts the gain by holding");
test.todo("shows what the money is in");
