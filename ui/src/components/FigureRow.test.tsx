// Figures across the top of a screen (requirement 11.27).

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { FigureRow } from "./FigureRow";

afterEach(cleanup);

test("pairs each label with its figure and note", () => {
  render(
    <FigureRow
      figures={[
        { label: "Spent", value: "$2,140", note: "usual $3,900" },
        { label: "Income", value: "$4,800" },
      ]}
    />,
  );

  const terms = screen.getAllByRole("term").map((term) => term.textContent);
  const details = screen.getAllByRole("definition").map((detail) => detail.textContent);
  expect(terms).toEqual(["Spent", "Income"]);
  expect(details).toEqual(["$2,140usual $3,900", "$4,800"]);
});

test("can keep every figure on one line", () => {
  const { container } = render(
    <FigureRow
      noWrap
      figures={[
        { label: "Gain from trades", value: "+$2,598", note: "14 trades" },
        { label: "Sold with a gain", value: "9 of 14", note: "64%" },
        { label: "Average held", value: "10 mo" },
      ]}
    />,
  );

  const row = container.querySelector("dl") as HTMLElement;
  expect(row.dataset.layout).toBe("no-wrap");
  expect(row.style.getPropertyValue("--figures")).toBe("3");
});
