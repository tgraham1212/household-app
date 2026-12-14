// Requirement 11.18: at most 7 colours, in the owner's order, and the rest as Other.

import { expect, test } from "vitest";

import { startingGroups } from "../fixtures/sample";
import { colourSeries } from "./cashFlowColours";

test("colours follow the owner's order and fold the rest into Other", () => {
  // Fourteen spending groups: the first 7 take colours 1 to 7, the other 7 are drawn together.
  const groups = startingGroups
    .filter((group) => group.counts_as === "spending")
    .map((group, position) => ({ name: group.name, values: [position + 1, 10] }));
  expect(groups).toHaveLength(14);
  const series = colourSeries(groups);
  expect(series.map((entry) => entry.color)).toEqual([
    "category-1",
    "category-2",
    "category-3",
    "category-4",
    "category-5",
    "category-6",
    "category-7",
    "mark-muted",
  ]);
  expect(series.slice(0, 7).map((entry) => entry.name)).toEqual(groups.slice(0, 7).map((group) => group.name));
  expect(series[7]).toEqual({ name: "Other", color: "mark-muted", values: [8 + 9 + 10 + 11 + 12 + 13 + 14, 70] });

  // One group's 9 categories: the first 7 take colours 1 to 7, the last 2 are Other.
  const transportation = startingGroups.find((group) => group.name === "Transportation")!;
  expect(transportation.categories).toHaveLength(9);
  const categories = colourSeries(transportation.categories.map((category) => ({ name: category.name, values: [1] })));
  expect(categories.map((entry) => entry.name)).toEqual([...transportation.categories.slice(0, 7).map((c) => c.name), "Other"]);
  expect(categories[7]).toEqual({ name: "Other", color: "mark-muted", values: [2] });

  // Seven or fewer need no Other.
  expect(colourSeries(groups.slice(0, 3)).map((entry) => entry.name)).not.toContain("Other");
});
