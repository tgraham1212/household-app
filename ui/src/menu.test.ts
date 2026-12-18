// An address for a view that is gone opens a view that is there.

import { expect, test } from "vitest";

import { knownPlace, VIEWS } from "./menu";

test("the old Income view opens the first view of Cash flow", () => {
  expect(knownPlace({ section: "cash-flow", view: "income" })).toEqual({ section: "cash-flow", view: "year-grid" });
});

test("a view that exists is kept, and an unknown tab opens the first place", () => {
  expect(knownPlace({ section: "cash-flow", view: "by-category" })).toEqual({ section: "cash-flow", view: "by-category" });
  expect(knownPlace({ section: "nowhere", view: "income" })).toEqual({ section: "overview", view: "overview" });
});

test("Cash flow's views are Year grid, Calendar, By category, Recurring and Register", () => {
  expect(VIEWS.filter((entry) => entry.section === "cash-flow").map((entry) => entry.label)).toEqual([
    "Year grid",
    "Calendar",
    "By category",
    "Recurring",
    "Register",
  ]);
});
