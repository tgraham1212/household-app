// The trend chart's reference line: a quiet dashed level to compare against,
// labelled at its right end (cash-flow-views, requirement 11.31).

import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { TrendChart } from "./TrendChart";

afterEach(cleanup);

const formats = {
  formatTick: (value: number) => `$${value}`,
  formatValue: (value: number) => `$${value}`,
};
const days = ["1", "2", "3", "4", "5", "6"];

test("draws a dashed reference line labelled at its end, apart from a projection", () => {
  const { container } = render(
    <TrendChart
      title="Added up"
      seriesName="Spent"
      // Frozen, as a story's or a store's figures may be: the chart must not write to them.
      points={days.slice(0, 3).map((label, index) => Object.freeze({ label, value: 100 * (index + 1) }))}
      reference={{ name: "usual month", points: days.map((label, index) => ({ label, value: 120 * (index + 1) })) }}
      {...formats}
    />,
  );
  // The label is written once, at the line's end.
  expect(container.textContent?.match(/usual month/g)).toHaveLength(1);
  // The reference is the one dashed line; the real line stays solid.
  const lines = [...container.querySelectorAll("path.recharts-line-curve")];
  expect(lines).toHaveLength(2);
  expect(lines.filter((path) => path.getAttribute("stroke-dasharray"))).toHaveLength(1);
  // It is not a projection: no likely range is named.
  expect(container.textContent).not.toMatch(/Likely range/);
  // The axis reaches past the reference's highest figure (720), though the real line stops at 300.
  expect(container.textContent).toContain("$800");
});

// The y of the text element holding `text`.
const textY = (container: HTMLElement, text: string): number => {
  const found = [...container.querySelectorAll("text")].find((each) => each.textContent === text);
  return Number(found!.getAttribute("y") ?? found!.querySelector("tspan")!.getAttribute("y"));
};

test("where the reference ends beside the last figure, their labels sit either side of the lines", () => {
  const ends = (real: number, usual: number) =>
    render(
      <TrendChart
        title="Added up"
        seriesName="Spent"
        points={days.map((label, index) => ({ label, value: (real / 6) * (index + 1) }))}
        reference={{ name: "usual month", points: days.map((label, index) => ({ label, value: (usual / 6) * (index + 1) })) }}
        {...formats}
      />,
    ).container;

  // Figures within a few pixels of each other: the two labels are always a full line of text apart.
  const LINE = 14;
  // Spending just below the usual month: the usual label stays above, the figure's goes beneath its dot.
  const below = ends(690, 700);
  expect(textY(below, "$690") - textY(below, "usual month")).toBeGreaterThan(LINE);
  cleanup();
  // Spending just above the usual month: the figure's label stays above, the usual label goes beneath.
  const above = ends(700, 690);
  expect(textY(above, "usual month") - textY(above, "$700")).toBeGreaterThan(LINE);
});
