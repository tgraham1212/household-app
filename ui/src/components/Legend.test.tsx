import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { categories, categoryLegend } from "../fixtures/sample";
import { Legend } from "./Legend";

afterEach(cleanup);

test("names and colours stay paired, in the fixed category order", () => {
  render(<Legend label="Categories" items={categoryLegend} />);

  const items = screen.getAllByRole("listitem");
  expect(items.map((item) => item.textContent)).toEqual([...categories]);
  items.forEach((item, position) => {
    const mark = item.querySelector("span");
    expect(mark?.getAttribute("data-color")).toBe(`category-${position + 1}`);
    expect(mark?.getAttribute("style")).toContain(`var(--color-category-${position + 1})`);
  });
});

test("a legend drawn in another order keeps each name with its own colour", () => {
  render(<Legend items={[...categoryLegend].reverse()} />);

  const dining = screen.getByText("Dining").querySelector("span");
  expect(dining?.getAttribute("data-color")).toBe("category-3");
});

test("the mark's shape follows how the series is drawn", () => {
  render(
    <Legend
      items={[
        { label: "Net worth", color: "accent", mark: "line" },
        { label: "Projection", color: "accent", mark: "dashed" },
        { label: "Likely range", color: "accent", mark: "band" },
        { label: "Housing", color: "category-1" },
      ]}
    />,
  );

  const shapes = screen.getAllByRole("listitem").map((item) => item.querySelector("span")?.getAttribute("data-mark"));
  expect(shapes).toEqual(["line", "dashed", "band", "box"]);
});
