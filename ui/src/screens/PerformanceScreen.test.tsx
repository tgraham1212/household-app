// Requirements 12.33 to 12.36: Investments › Performance.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Performance } from "../api/client";
import { brokerage, performance, roth } from "../fixtures/sample";
import { PerformanceChoice, PerformanceScreen } from "./PerformanceScreen";

afterEach(cleanup);

const usd = (minor: number) => ({ minor, currency: "USD" });

/** Each figure's label with what is written under it. */
const figures = () =>
  Object.fromEntries(screen.getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]));

/** The names in a chart's legend, with how each is drawn. */
const legend = (name: string) =>
  within(screen.getByRole("figure", { name }))
    .getAllByRole("listitem")
    .map((item) => `${item.textContent} ${item.querySelector("span")?.getAttribute("data-mark")}`);

test("shows the figures for the period and accounts chosen", () => {
  // Two years and all investment accounts are chosen when Performance opens.
  const onPeriod = vi.fn();
  const onAccounts = vi.fn();
  render(<PerformanceChoice performance={performance} period="2Y" accounts="all" onPeriod={onPeriod} onAccounts={onAccounts} />);
  const periods = within(screen.getByRole("group", { name: "Period" })).getAllByRole("button");
  expect(periods.map((button) => button.textContent)).toEqual(["3M", "6M", "YTD", "1Y", "2Y"]);
  expect(screen.getByRole("button", { name: "2 years" }).getAttribute("aria-pressed")).toBe("true");
  const accounts = screen.getByRole("combobox", { name: "Accounts" }) as HTMLSelectElement;
  expect(accounts.selectedOptions[0].textContent).toBe("All investment accounts");
  expect([...accounts.options].map((option) => option.textContent)).toEqual([
    "All investment accounts",
    "Retirement",
    "Brokerage",
    "Rollover IRA",
    "Roth IRA",
    "Brokerage",
  ]);
  fireEvent.click(screen.getByRole("button", { name: "year to date" }));
  fireEvent.change(accounts, { target: { value: "9" } });
  expect(onPeriod).toHaveBeenCalledWith("YTD");
  expect(onAccounts).toHaveBeenCalledWith("9");
  cleanup();

  render(<PerformanceScreen performance={performance} />);
  expect(figures()).toEqual({
    Value: "$262k3 accounts",
    "Gain, 2 years": "+$41,575after $26,000 put in",
    "Return, 2 years": "+19.8%+12.6% over 1 year",
    "S&P 500, 2 years": "+23.4%you are −3.6 pts against it",
    "Dividends, 2 years": "$7,357",
  });
  cleanup();

  // The Roth IRA alone: every figure, the chart and the breakdown cover it alone.
  const rothOnly: Performance = {
    ...performance,
    accounts: "9",
    figures: { ...performance.figures, value: usd(3100000), gain: usd(635000), put_in: usd(0), return: 25.9, dividends: usd(41000) },
    chart: { ...performance.chart, lines: performance.chart.lines.filter((line) => line.account.id === roth.id) },
    breakdown: { start: usd(2465000), put_in: usd(0), dividends: usd(41000), price_changes: usd(594000), end: usd(3100000) },
  };
  render(<PerformanceScreen performance={rothOnly} />);
  expect(figures()["Value"]).toBe("$31k1 account");
  expect(figures()["Return, 2 years"]).toBe("+25.9%+12.6% over 1 year");
  expect(legend("Return since the start")).toEqual(["Roth IRA line", "S&P 500 dashed"]);
  expect(screen.getByRole("figure", { name: "Change in value" }).textContent).toContain("=Now$31,000");
});

test("charts each account against the S&P 500", () => {
  // Three accounts: three solid lines and a dashed S&P 500, each named.
  render(<PerformanceScreen performance={performance} />);
  expect(legend("Return since the start")).toEqual([
    "Rollover IRA line",
    "Roth IRA line",
    "Brokerage line",
    "S&P 500 dashed",
  ]);
  const chart = screen.getByRole("figure", { name: "Return since the start" });
  expect(chart.textContent).toContain("Brokerage +21.5%");
  expect(chart.textContent).toContain("S&P 500 +23.4%");

  // Value: each account's value in dollars, and no S&P 500 line.
  fireEvent.click(screen.getByRole("button", { name: "Value" }));
  expect(screen.getByRole("heading", { name: "Value" })).toBeTruthy();
  expect(legend("Value")).toEqual(["Rollover IRA line", "Roth IRA line", "Brokerage line"]);
  expect(screen.getByRole("figure", { name: "Value" }).textContent).toContain(`${brokerage.name} $143k`);
});

test("splits the change in value on one line", () => {
  // Two years: 200,000 + 24,000 + 6,000 + 32,000 = 262,000 in whole dollars.
  const twoYears: Performance = {
    ...performance,
    breakdown: {
      start: usd(20000000),
      put_in: usd(2400000),
      dividends: usd(600000),
      price_changes: usd(3200000),
      end: usd(26200000),
    },
  };
  render(<PerformanceScreen performance={twoYears} />);

  const breakdown = screen.getByRole("figure", { name: "Change in value" });
  expect(breakdown.textContent).toBe(
    "Value, Dec 24$200,000+Put in$24,000+Dividends$6,000+Price changes$32,000=Now$262,000",
  );
  const bar = [...breakdown.querySelectorAll<HTMLElement>("[data-part]")].map((part) => [
    part.dataset.part,
    Number(part.style.flexGrow).toFixed(4),
  ]);
  expect(bar).toEqual([
    ["Value, Dec 24", (200 / 262).toFixed(4)],
    ["Put in", (24 / 262).toFixed(4)],
    ["Dividends", (6 / 262).toFixed(4)],
    ["Price changes", (32 / 262).toFixed(4)],
  ]);
});

test("lists each account against the S&P 500", () => {
  // 2 Retirement accounts and 1 Brokerage account.
  render(
    <PerformanceScreen
      performance={{
        ...performance,
        checks: [
          { account: brokerage, day: "2026-03-02", rebuilt: usd(4800000), balance: usd(5000000) },
          { account: brokerage, holding: "NFBND", day: "2026-12-13", rebuilt: usd(98400000), broker: usd(984000) },
          { account: brokerage, holding: "NFSTK", below_zero: "2026-05-31" },
        ],
      }}
    />,
  );

  const table = screen.getByRole("table", { name: "Each account against the S&P 500" });
  const rows = within(table)
    .getAllByRole("row")
    .slice(1)
    .map((row) => row.textContent);
  expect(rows).toEqual([
    "Retirement$119k$89k$14k+$16,65646%",
    "Rollover IRA …8842$88k$64k$14k+$10,306+9.5%+14.9%−8.5 pts34%",
    "Roth IRA …2210$31k$25k$0+$6,350+16.5%+25.9%+2.5 pts12%",
    "Brokerage$143k$106k$12k+$24,91855%",
    "Brokerage …3306$143k$106k$12k+$24,918+13.6%+21.5%−1.9 pts55%",
    "S&P 500, for comparison+14.9%+23.4%",
    "All accounts$262k$195k$26k+$41,575+12.6%+19.8%−3.6 pts100%",
  ]);
  const shares = performance.by_account.groups.flatMap((group) => group.accounts.map((row) => row.share ?? 0));
  expect(shares.reduce((sum, share) => sum + share, 0)).toBeCloseTo(100, 5);

  // The account named by the check of the rebuilt values, with the day and both figures.
  const checks = within(screen.getByRole("list", { name: "Checks" })).getAllByRole("listitem");
  expect(checks.map((item) => item.textContent)).toEqual([
    "Brokerage …3306: On 2 Mar 2026 the value worked out from the activity was $48,000 and the balance $50,000, so past values may be wrong.",
    // A holding far from the broker's value (12.46).
    "Brokerage …3306: On 13 Dec 2026 NFBND was worth $984,000 at the app's price and $9,840 at the broker's, so its values may be wrong.",
    // A holding that working back took below 0 shares (12.52).
    "Brokerage …3306: Working back from the activity, NFSTK would fall below 0 shares on 31 May 2026 and before, so a sale may be missing. It is counted as 0 there.",
  ]);
});
