// Requirement 11.14, scenario "No whole month yet": a profile whose history begins this
// month draws every Cash flow view, shows no usual month, and says why.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { noHistory } from "../fixtures/sample";
import { ByCategoryScreen } from "./ByCategoryScreen";
import { CalendarScreen } from "./CalendarScreen";
import { IncomeScreen } from "./IncomeScreen";
import { OverviewScreen } from "./OverviewScreen";
import { RecurringScreen } from "./RecurringScreen";
import { YearGridScreen } from "./YearGridScreen";

afterEach(cleanup);

/** The Usual figure's words: its value, then its note. */
function usualFigure(): string {
  const term = screen.getAllByRole("term").find((each) => each.textContent?.startsWith("Usual"))!;
  return term.nextElementSibling!.textContent!;
}

test("the Overview says there is not yet a whole month of history", () => {
  const { rerender } = render(<OverviewScreen overview={noHistory.overview} />);
  expect(usualFigure()).toBe("not yetno whole month of history yet");

  rerender(<OverviewScreen overview={noHistory.overviewYear} />);
  expect(usualFigure()).toBe("not yetno whole month of history yet");
  // The months are drawn with no usual line to measure them against.
  expect(screen.queryByText("Usual month")).toBeNull();
});

test("By category says there is not yet a whole month of history", () => {
  const { rerender } = render(<ByCategoryScreen data={noHistory.byGroup} show="table" />);
  expect(screen.getByText("no whole month of history yet")).toBeTruthy();
  rerender(<ByCategoryScreen data={noHistory.byGroup} show="charts" />);
  expect(screen.getByText("no whole month of history yet")).toBeTruthy();
});

test("every other Cash flow view draws with nothing in it", () => {
  for (const show of ["table", "charts"] as const) {
    render(<YearGridScreen grid={noHistory.yearGrid} show={show} />);
    render(<IncomeScreen income={noHistory.income} show={show} />);
    cleanup();
  }
  render(<RecurringScreen recurring={noHistory.recurring} onMark={() => {}} />);
  render(<CalendarScreen month={noHistory.calendar} />);
});
