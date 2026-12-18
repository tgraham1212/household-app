// The screen-fill check: requirements 7.20, 7.21 and 7.22 (docs/style-guide.md, "Filling
// the window"). Each window size is its own Playwright project. Every view of the five tabs
// is measured once, in each of its choices, and the three rules are judged on those
// measures.

import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { type Box, LIMITS, largestEmpty, percent, usedSquares, widthShare } from "./fill-math";
import { CHECKED_VIEWS, type Chart, type Measure, choices, choose, measure, open } from "./measure";
import { runDir } from "./run";

interface Gap {
  view: string;
  choice: string;
  size: string;
  issue: number;
  measured: string;
}

/** Views with charts but, for now, no growing chart (design Decision 5), and why. */
const NO_GROWING_CHART: Record<string, string> = {
  "cash-flow/calendar": "the calendar is redrawn from the mock-ups (#23)",
};

const GAPS: Gap[] = JSON.parse(readFileSync(new URL("./known-gaps.json", import.meta.url), "utf8")).gaps;

interface Page {
  view: string;
  /** "" for the view as it opens, or "Period 3M", "Show Charts" and so on. */
  choice: string;
  measure: Measure;
}

let pages: Page[] = [];

const where = (page: { view: string; choice: string }) => (page.choice ? `${page.view} (${page.choice})` : page.view);

/** How far above its box's foot the content beside a chart may end and still count as level. */
const LEVEL_PX = 16;

/** True when content beside a chart (in its row, not above or below it) reaches down to the
 * foot of the chart's box: the chart is as tall as its row, so it does not make the page longer. */
function levelWithBeside(chart: Chart, content: Box[]): boolean {
  const space = chart.space;
  if (!space) return false;
  const foot = space.y + space.height;
  return content.some(
    (box) =>
      (box.x >= space.x + space.width || box.x + box.width <= space.x) &&
      box.y < foot &&
      box.y + box.height > space.y &&
      box.y + box.height >= foot - LEVEL_PX,
  );
}

// Each window size is measured once and kept in the run's folder. After a failed test,
// Playwright starts a new worker for the next one, which reads the measures back instead
// of visiting every page again.
test.beforeAll(async ({ browser }, info) => {
  const kept = join(runDir(), `measures-${info.project.name}.json`);
  if (existsSync(kept)) {
    pages = JSON.parse(readFileSync(kept, "utf8"));
    return;
  }
  const context = await browser.newContext(info.project.use);
  const page = await context.newPage();
  await page.goto("/");
  for (const view of CHECKED_VIEWS) {
    await open(page, view);
    pages.push({ view, choice: "", measure: await measure(page) });
    for (const { group, option } of await choices(page)) {
      await choose(page, group, option);
      pages.push({ view, choice: `${group} ${option}`, measure: await measure(page) });
    }
  }
  await context.close();
  writeFileSync(kept, JSON.stringify(pages));
});

test("every chart fills the width of its space", () => {
  const failures: string[] = [];
  for (const page of pages) {
    for (const chart of page.measure.charts) {
      if (!chart.space) {
        failures.push(`${where(page)}: "${chart.name}" is not drawn in a chart box (ui/src/charts/ChartBox.tsx).`);
        continue;
      }
      const share = widthShare(chart.chart.width, chart.space.width);
      if (share < LIMITS.chartWidth) {
        failures.push(
          `${where(page)}: "${chart.name}" is ${Math.round(chart.chart.width)} pixels wide, ` +
            `${percent(share)} of its space's ${Math.round(chart.space.width)}; at least ${percent(LIMITS.chartWidth)} is wanted.`,
        );
      }
    }
  }
  expect(failures, failures.join("\n")).toEqual([]);
});

test("the main chart grows with the window", () => {
  const failures: string[] = [];
  for (const page of pages) {
    const { charts, window, area, content } = page.measure;
    if (charts.length === 0) continue;
    for (const chart of charts) {
      if (chart.smallest !== null && chart.chart.height < chart.smallest - 1) {
        failures.push(
          `${where(page)}: "${chart.name}" is ${Math.round(chart.chart.height)} pixels tall, ` +
            `below its smallest height of ${chart.smallest}.`,
        );
      }
    }
    const growing = charts.filter((chart) => chart.grows);
    if (growing.length === 0) {
      if (!NO_GROWING_CHART[page.view]) failures.push(`${where(page)}: no chart grows with the window.`);
      continue;
    }
    // Either the page reaches the window's foot, or it is taller than the window and its
    // growing charts are at their smallest height.
    const lowest = Math.max(...content.map((box) => box.y + box.height));
    const left = window.height - lowest;
    const pageIsTaller = area.y + area.height > window.height + 1;
    if (pageIsTaller) {
      for (const chart of growing) {
        if (chart.smallest !== null && chart.chart.height > chart.smallest + 1 && !levelWithBeside(chart, content)) {
          failures.push(
            `${where(page)}: "${chart.name}" grew to ${Math.round(chart.chart.height)} pixels on a page ` +
              `taller than the window and above what is beside it; it should stay at ${chart.smallest}.`,
          );
        }
      }
    } else if (left > LIMITS.empty * window.height) {
      failures.push(
        `${where(page)}: the screen ends ${Math.round(left)} pixels above the window's foot ` +
          `(${percent(left / window.height)} of its height); its growing chart should take that space.`,
      );
    }
  }
  expect(failures, failures.join("\n")).toEqual([]);
});

test("no screen leaves a large area empty", ({}, info) => {
  const size = info.project.name;
  const failures: string[] = [];
  const known: string[] = [];
  for (const gap of GAPS) {
    if (!Number.isInteger(gap.issue) || gap.issue <= 0) {
      failures.push(`known-gaps.json: ${where(gap)} at ${gap.size} names no issue that will fix it.`);
    }
    if (!pages.some((page) => page.view === gap.view && page.choice === gap.choice) && gap.size === size) {
      failures.push(`known-gaps.json: ${where(gap)} is not a page of the check; take it off the list.`);
    }
  }
  for (const page of pages) {
    const empty = largestEmpty(usedSquares(page.measure.area, page.measure.content));
    const gap = GAPS.find((entry) => entry.view === page.view && entry.choice === page.choice && entry.size === size);
    if (empty.share > LIMITS.empty) {
      if (gap) known.push(`${where(page)}: ${percent(empty.share)} empty, a known gap (#${gap.issue}).`);
      else {
        failures.push(
          `${where(page)}: an area of ${percent(empty.share)} of the screen is empty; at most ` +
            `${percent(LIMITS.empty)} is allowed.`,
        );
      }
    } else if (gap) {
      failures.push(
        `${where(page)}: now ${percent(empty.share)} empty, within the limit; take it off known-gaps.json (#${gap.issue}).`,
      );
    }
  }
  if (known.length > 0) info.annotations.push({ type: "known gaps", description: known.join("\n") });
  console.log(known.length > 0 ? `Known gaps at ${size}:\n${known.join("\n")}` : `No known gaps at ${size}.`);
  expect(failures, failures.join("\n")).toEqual([]);
});
