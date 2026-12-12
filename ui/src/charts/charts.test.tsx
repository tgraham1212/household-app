// Requirement 7.13: a chart with 2 or more series names each one in words.

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { categories, CURRENCY, months, netWorth, projection, spending, spendingSeries, usual } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { ColumnsAgainstUsual } from "./ColumnsAgainstUsual";
import { StackedColumns } from "./StackedColumns";
import { roundTicks } from "./theme";
import { TrendChart } from "./TrendChart";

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

test("a chart draws one mark for each figure it is given", () => {
  const { container } = render(
    <StackedColumns title="Spending by category" labels={months} series={spendingSeries} {...formats} />,
  );

  // 12 months of 7 categories.
  expect(container.querySelectorAll("svg rect[rx]")).toHaveLength(12 * 7);
});
