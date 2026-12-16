// The range line names each series, and its pointer box gives the year, the three figures and
// today's dollars (requirements 7.13 and 14.18).

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { dollars, thousands } from "../screens/investmentParts";
import { RangeLine, RangeTip, rangeTicks } from "./RangeLine";

afterEach(cleanup);

const labels = ["2026", "2027", "2028"];
const formats = { formatTick: thousands, formatValue: dollars };

test("every series is named in words, and a small chart has no legend of its own", () => {
  const big = render(
    <RangeLine title="Net worth" labels={labels} expected={[100, 200, 300]} low={[100, 150, 200]} high={[100, 250, 400]} {...formats} />,
  );
  const legend = within(screen.getByRole("figure", { name: "Net worth" })).getAllByRole("listitem");
  expect(legend.map((item) => item.textContent)).toEqual(["Expected", "Low and high", "Range"]);
  big.unmount();

  render(
    <RangeLine compact title="Cash" labels={labels} expected={[100, 200, 300]} low={[100, 200, 300]} high={[100, 200, 300]} {...formats} />,
  );
  expect(within(screen.getByRole("figure", { name: "Cash" })).queryByRole("list")).toBeNull();
});

test("the pointer box gives the year, expected, low, high and today's dollars", () => {
  render(
    <RangeTip row={{ label: "2046", expected: 220000000, low: 180000000, high: 260000000, today: 134000000 }} formatValue={dollars} />,
  );
  expect(screen.getByText("2046")).toBeTruthy();
  expect(screen.getByText("Expected: $2,200,000")).toBeTruthy();
  expect(screen.getByText("Low: $1,800,000")).toBeTruthy();
  expect(screen.getByText("High: $2,600,000")).toBeTruthy();
  expect(screen.getByText("In today's dollars: $1,340,000")).toBeTruthy();
});

test("charts that are compared are given one set of ticks that covers all of them", () => {
  const ticks = rangeTicks([[100000, 250000], [-40000, 900000]]);
  expect(ticks[0]).toBeLessThanOrEqual(-40000);
  expect(ticks[ticks.length - 1]).toBeGreaterThanOrEqual(900000);
});
