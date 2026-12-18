// Requirement 7.13: a chart with 2 or more series names each one in words.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import {
  categories,
  CURRENCY,
  holdingOpened,
  homeMortgage,
  months,
  netWorth,
  netWorthSample,
  performance,
  projection,
  spending,
  spendingSeries,
  tradesSample,
  usual,
} from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { ColumnsAgainstUsual } from "./ColumnsAgainstUsual";
import { LoanYears } from "./LoanYears";
import { MonthParts } from "./MonthParts";
import { lineTicks, NetWorthLine } from "./NetWorthLine";
import { PriceChart } from "./PriceChart";
import { ReturnChart, spread } from "./ReturnChart";
import { StackedColumns } from "./StackedColumns";
import { CashAhead, nameWidth, placeNames } from "./CashAhead";
import { categoryColor, netWorthPartColors } from "../tokens/tokens";
import { roundTicks } from "./theme";
import { placeLabels, TradeDots } from "./TradeDots";
import { TrendChart } from "./TrendChart";
import { ValueBreakdown } from "./ValueBreakdown";

afterEach(cleanup);

const formats = {
  formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
  formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
};

// The names in a chart's legend, each with the colour token of its mark.
function legendOf(chart: HTMLElement): [name: string | null, color: string | null | undefined][] {
  return within(chart)
    .getAllByRole("listitem")
    .map((item) => [item.textContent, item.querySelector("span")?.getAttribute("data-color")]);
}

test("every series is named in words", () => {
  // A stacked chart of 7 categories: the legend names all 7 beside their colours.
  const stacked = render(
    <StackedColumns title="Spending by category" labels={months} series={spendingSeries} {...formats} />,
  );
  const stackedChart = screen.getByRole("figure", { name: "Spending by category" });
  expect(legendOf(stackedChart)).toEqual(categories.map((name, position) => [name, `category-${position + 1}`]));
  stacked.unmount();

  // A chart of 1 series: its title names the series and it has no legend.
  const single = render(<TrendChart title="Net worth" seriesName="Net worth" points={netWorth} {...formats} />);
  const singleChart = screen.getByRole("figure", { name: "Net worth" });
  expect(within(singleChart).queryByRole("list")).toBeNull();
  single.unmount();

  const oneColumn = render(
    <StackedColumns title="Groceries" labels={months} series={spendingSeries.slice(1, 2)} {...formats} />,
  );
  expect(within(screen.getByRole("figure", { name: "Groceries" })).queryByRole("list")).toBeNull();
  oneColumn.unmount();

  // A line with a projection is 3 series: the line, the projection and its range.
  const trend = render(
    <TrendChart title="Net worth" seriesName="Net worth" points={netWorth} projection={projection} {...formats} />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "Net worth" })).map(([name]) => name)).toEqual([
    "Net worth",
    "Projection",
    "Likely range",
  ]);
  trend.unmount();

  // Columns against the usual level: the key names the latest month, the rest and the line.
  render(
    <ColumnsAgainstUsual
      title="Dining"
      labels={months}
      values={spending.Dining}
      usual={usual("Dining")}
      {...formats}
    />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "Dining" })).map(([name]) => name)).toEqual([
    "Nov",
    "Earlier months",
    "Usual month",
  ]);
  cleanup();

  // Each account's return against the S&P 500: a line each, the S&P 500 dashed.
  const percent = (value: number) => `${value}%`;
  render(
    <ReturnChart
      title="Return"
      days={performance.chart.days}
      lines={performance.chart.lines.map((line, position) => ({
        name: line.account.name,
        color: categoryColor(position),
        values: line.returns,
      }))}
      reference={{ name: "S&P 500", values: performance.chart.market }}
      formatTick={percent}
      formatValue={percent}
    />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "Return" }))).toEqual([
    ["Rollover IRA", "category-1"],
    ["Roth IRA", "category-2"],
    ["Brokerage", "category-3"],
    ["S&P 500", "text-quiet"],
  ]);
  cleanup();

  // A holding's price: the price, the buys and the average paid.
  render(
    <PriceChart
      title="AAPL price"
      prices={holdingOpened.prices.map(({ on, close }) => ({ day: on, close: Number(close) }))}
      buys={holdingOpened.buys.map((buy) => ({ day: buy.on, price: Number(buy.price), what: `${buy.shares} shares` }))}
      average={162}
      {...formats}
    />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "AAPL price" })).map(([name]) => name)).toEqual([
    "Price",
    "A buy",
    "Average paid",
  ]);
  cleanup();

  // Trades as dots, in two groups.
  render(
    <TradeDots
      title="Each trade"
      dots={tradesSample.trades.map((trade) => ({
        label: trade.symbol ?? trade.name,
        group: trade.account.type === "brokerage" ? "Brokerage" : "Retirement",
        days: trade.days_held,
        percent: trade.return ?? 0,
        paid: trade.paid?.minor ?? 0,
        details: [],
      }))}
      groups={[
        { name: "Brokerage", color: "category-2" },
        { name: "Retirement", color: "category-1" },
      ]}
      formatPercent={percent}
    />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "Each trade" }))).toEqual([
    ["Brokerage", "category-2"],
    ["Retirement", "category-1"],
  ]);
  cleanup();

  // The change in value names every part in words on its one line.
  render(
    <ValueBreakdown
      title="Change in value"
      parts={[
        { label: "Value, Dec 24", minor: 19465000, color: "mark-muted" },
        { label: "Put in", minor: 2600000, color: "category-7" },
      ]}
      end={{ label: "Now", minor: 22065000 }}
      formatValue={formats.formatValue}
    />,
  );
  expect(screen.getByRole("figure", { name: "Change in value" }).textContent).toBe(
    "Value, Dec 24$194,650.00+Put in$26,000.00=Now$220,650.00",
  );
  cleanup();

  // Net worth's line is one series, named by its title.
  render(
    <NetWorthLine
      title="Net worth"
      days={netWorthSample.month_ends.map(({ on }) => on)}
      values={netWorthSample.month_ends.map(({ net_worth }) => net_worth.minor)}
      {...formats}
    />,
  );
  expect(within(screen.getByRole("figure", { name: "Net worth" })).queryByRole("list")).toBeNull();
  cleanup();

  // What moved net worth: each part beside its colour, and the net change as a line.
  const { months: moved } = netWorthSample;
  render(
    <MonthParts
      title="What moved it"
      days={moved.map(({ on }) => on)}
      parts={[
        { name: "Saved", color: netWorthPartColors.saved, values: moved.map(({ saved }) => saved.minor) },
        { name: "Markets", color: netWorthPartColors.markets, values: moved.map(({ markets }) => markets.minor) },
        {
          name: "Home values",
          color: netWorthPartColors.home_values,
          values: moved.map(({ home_values }) => home_values.minor),
        },
      ]}
      change={moved.map(({ change }) => change.minor)}
      {...formats}
    />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "What moved it" }))).toEqual([
    ["Saved", "category-5"],
    ["Markets", "category-2"],
    ["Home values", "category-6"],
    ["Net change", "text"],
  ]);
  cleanup();

  // A loan's years: principal and interest.
  render(
    <LoanYears
      title="Home Mortgage, each year"
      years={homeMortgage.years.map(({ year, principal, interest }) => ({
        year,
        principal: principal.minor,
        interest: interest.minor,
      }))}
      {...formats}
    />,
  );
  expect(legendOf(screen.getByRole("figure", { name: "Home Mortgage, each year" }))).toEqual([
    ["Principal", "category-2"],
    ["Interest", "mark-muted"],
  ]);
  // It draws many charts, and passed 5 s when the machine was busy: the whole-screen limit.
}, 30_000);

test("the month parts tell a month's figures when the keyboard reaches the chart", () => {
  // The pointer box gets only whole cents, as the screen's money formats require.
  const { months: moved } = netWorthSample;
  const strict = (minor: number) => formatMoney(minor, CURRENCY);
  render(
    <MonthParts
      title="What moved it"
      days={moved.map(({ on }) => on)}
      parts={[
        { name: "Saved", color: netWorthPartColors.saved, values: moved.map(({ saved }) => saved.minor) },
        { name: "Markets", color: netWorthPartColors.markets, values: moved.map(({ markets }) => markets.minor) },
      ]}
      change={moved.map(({ change }) => change.minor)}
      formatTick={strict}
      formatValue={strict}
    />,
  );
  const chart = screen.getByRole("figure", { name: "What moved it" }).querySelector("svg[tabindex]") as SVGElement;
  fireEvent.focus(chart);
  const box = document.querySelector(".recharts-tooltip-wrapper") as HTMLElement;
  const [first] = moved;
  expect(box.textContent).toContain(`Saved : ${strict(first.saved.minor)}`);
  expect(box.textContent).toContain(`Net change : ${strict(first.change.minor)}`);
  expect(box.textContent).not.toContain(first.on);
});

test("names at the ends of lines are spread so they do not overlap", () => {
  // Two lines ending 4 pixels apart are written 13 apart; one far away stays where it is.
  expect(spread([100, 104, 200], 13)).toEqual([100, 113, 200]);
  expect(spread([50, 40, 45], 13)).toEqual([66, 40, 53]);
});

test("the value axis is labelled in round numbers that cover the figures", () => {
  // Amounts are in cents: 0 to $3,785 is labelled every $1,000.
  expect(roundTicks(0, 378500)).toEqual([0, 100000, 200000, 300000, 400000]);
  // An axis that does not start at zero: $182,400 to $274,506.
  expect(roundTicks(18240000, 27450600)).toEqual([17500000, 20000000, 22500000, 25000000, 27500000]);
  // Fewer steps for a small chart.
  expect(roundTicks(0, 47200, 2)).toEqual([0, 25000, 50000]);
  // A figure that lands exactly on a round number needs no step above it.
  expect(roundTicks(0, 400000)).toEqual([0, 100000, 200000, 300000, 400000]);
  // Every figure the same, or all zero, still gives an axis.
  expect(roundTicks(165000, 165000)).toEqual([150000, 200000]);
  expect(roundTicks(0, 0)).toEqual([0, 1]);
});

test("the net worth line's axis starts near its figures when all are above 0", () => {
  // $419,000 to $520,000: the axis starts above 0, at or below the lowest, and covers the highest.
  const near = lineTicks([41900000, 52000000]);
  expect(near[0]).toBeGreaterThan(0);
  expect(near[0]).toBeLessThanOrEqual(41900000);
  expect(near[near.length - 1]).toBeGreaterThanOrEqual(52000000);
  // A lowest figure smaller than a step still starts above 0.
  const small = lineTicks([90000, 52000000]);
  expect(small[0]).toBe(90000);
  expect(small[small.length - 1]).toBeGreaterThanOrEqual(52000000);
  // A figure below 0 brings 0 onto the axis.
  expect(lineTicks([-500000, 2000000])).toContain(0);
});

test("a chart draws one mark for each figure it is given", () => {
  const { container } = render(
    <StackedColumns title="Spending by category" labels={months} series={spendingSeries} {...formats} />,
  );

  // 12 months of 7 categories.
  expect(container.querySelectorAll("svg rect[rx]")).toHaveLength(12 * 7);
});

test("names of crowded dots never overlap", () => {
  const plot = { x: 0, y: 0, width: 300, height: 200 };
  const dot = (label: string, x: number, y: number, weight: number) => ({ label, x, y, r: 5, weight });
  // Three dots almost on top of one another: the heaviest is named on the right,
  // the next on the left, and the third has no room left and goes unnamed.
  expect(placeLabels([dot("AAA", 100, 100, 10), dot("BBB", 102, 100, 5), dot("CCC", 101, 100, 1)], plot)).toEqual([
    { x: 109, y: 100, anchor: "start" },
    { x: 93, y: 100, anchor: "end" },
    null,
  ]);
  // A dot at the right edge is named on its left, inside the plot.
  expect(placeLabels([dot("EDGE", 295, 50, 1)], plot)).toEqual([{ x: 286, y: 50, anchor: "end" }]);
});

test("names of bills due in months next to each other go either side of the line", () => {
  const { container } = render(
    <CashAhead
      title="Cash ahead"
      points={[
        { label: "Jan", value: 2_000_000, bills: [] },
        { label: "Feb", value: 1_900_000, bills: [{ name: "Home insurance", amount: 120_000 }] },
        { label: "Mar", value: 1_800_000, bills: [{ name: "Property taxes", amount: 300_000 }] },
        { label: "Apr", value: 1_900_000, bills: [] },
        { label: "May", value: 1_900_000, bills: [] },
        { label: "Jun", value: 1_900_000, bills: [] },
      ]}
      {...formats}
      width={320}
    />,
  );
  const y = (name: string) => {
    const text = [...container.querySelectorAll("text")].find((element) => element.textContent === name);
    expect(text, name).toBeDefined();
    return Number(text?.getAttribute("y"));
  };
  const dot = (index: number) => Number(container.querySelectorAll(".recharts-reference-dot circle")[index].getAttribute("cy"));
  expect(y("Home insurance")).toBeGreaterThan(dot(0));
  expect(y("Property taxes")).toBeLessThan(dot(1));
});

test("names of bills along the cash line never overlap, however close the bills", () => {
  const names = ["Riverbend Water & Sewer", "Riverbend Water & Sewer", "Riverbend Water & Sewer", "Lakeview Cabin Rentals", "Riverbend Water & Sewer"];
  const xs = [60, 150, 240, 270, 330];
  const placed = names.map((name, index) => ({ x: xs[index], width: nameWidth(name) }));
  const rows = placeNames(placed);
  placed.forEach((one, i) =>
    placed.forEach((other, j) => {
      if (i < j && rows[i] === rows[j]) {
        expect(Math.abs(one.x - other.x), `${names[i]} and ${names[j]}`).toBeGreaterThanOrEqual((one.width + other.width) / 2);
      }
    }),
  );
  expect(new Set(rows).size).toBeGreaterThan(1);
});

// chart-fixes (#67): written in the build; named by requirement 14.21.
test.todo("marks the months with bills beyond the usual by their total");
