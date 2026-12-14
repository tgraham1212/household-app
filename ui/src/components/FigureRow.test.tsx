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
