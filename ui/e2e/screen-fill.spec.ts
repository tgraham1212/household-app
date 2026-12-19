// The screen-fill check: requirements 7.20 to 7.24 (docs/style-guide.md, "Filling the
// window"). Each window size is its own Playwright project. Every view of the five tabs is
// measured once, in each of its choices, and the rules are judged on those measures.

import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type TestInfo } from "@playwright/test";
import { type Box, LIMITS, largestEmpty, overlaps, pastEdge, percent, usedSquares, widthShare } from "./fill-math";
import { CHECKED_VIEWS, type Chart, type Measure, choices, choose, measure, narrow, open } from "./measure";
import { runDir } from "./run";

/** A page allowed, for now, to break a rule: 7.22 ("empty"), 7.23 ("overlap") or 7.24
 * ("edge"). */
interface Gap {
  rule: "empty" | "overlap" | "edge";
  view: string;
  choice: string;
  size: string;
  issue: number;
  measured: string;
}

/** Views with charts but, for now, no growing chart, and why. */
const NO_GROWING_CHART: Record<string, string> = {};

const GAPS: Gap[] = JSON.parse(readFileSync(new URL("./known-gaps.json", import.meta.url), "utf8")).gaps;

interface Page {
  view: string;
  /** "" for the view as it opens, or "Period 3M", "Group or category Income" and so on. */
  choice: string;
  measure: Measure;
}

let pages: Page[] = [];

const where = (page: { view: string; choice: string }) => (page.choice ? `${page.view} (${page.choice})` : page.view);

/** How far apart two feet may be and still count as level (requirement 7.21). */
const LEVEL_PX = 16;

const foot = (box: Box) => box.y + box.height;

/** The content beside a chart's space: in its row, not above or below it. */
function beside(space: Box, content: Box[]): Box[] {
  return content.filter(
    (box) => (box.x >= space.x + space.width || box.x + box.width <= space.x) && box.y < foot(space) && foot(box) > space.y,
  );
}

/** The foot of a page's lowest content. */
const lowest = (content: Box[]) => Math.max(...content.map(foot));

/** True when a chart that grows with the window is at its largest height. */
const atLargest = (chart: Chart) => chart.largest !== null && chart.chart.height >= chart.largest - 1;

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
    for (const { group, option } of await choices(page, view)) {
      await choose(page, group, option);
      pages.push({ view, choice: `${group} ${option}`, measure: await measure(page) });
    }
    if (await narrow(page, view)) pages.push({ view, choice: "searched and filtered", measure: await measure(page) });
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
    const pageIsTaller = foot(area) > window.height + 1;
    for (const chart of charts) {
      const tall = Math.round(chart.chart.height);
      const name = `${where(page)}: "${chart.name}"`;
      if (chart.smallest !== null && chart.chart.height < chart.smallest - 1) {
        failures.push(`${name} is ${tall} pixels tall, below its smallest height of ${chart.smallest}.`);
      }
      if (chart.grows === "row" && chart.space && chart.smallest !== null) {
        // As tall as its row: level with what is beside it, or at its smallest height
        // when it is itself the tallest thing in the row.
        const next = beside(chart.space, content);
        const rowFoot = next.length > 0 ? lowest(next) : foot(chart.space);
        if (rowFoot > foot(chart.space) + LEVEL_PX) {
          failures.push(
            `${name} ends ${Math.round(rowFoot - foot(chart.space))} pixels above what is beside it; ` +
              `it should be as tall as its row.`,
          );
        } else if (chart.chart.height > chart.smallest + 1 && rowFoot < foot(chart.space) - LEVEL_PX) {
          failures.push(
            `${name} is ${tall} pixels tall, taller than its row; it should line up with what is beside it ` +
              `or stay at ${chart.smallest}.`,
          );
        }
      }
      if (chart.grows === "window" && chart.smallest !== null && chart.largest !== null) {
        if (chart.chart.height > chart.largest + 1) {
          failures.push(`${name} is ${tall} pixels tall, over its largest height of ${chart.largest}.`);
        } else if (pageIsTaller && chart.chart.height > chart.smallest + 1) {
          failures.push(`${name} grew to ${tall} pixels on a page taller than the window; it should stay at ${chart.smallest}.`);
        }
      }
    }
    const growing = charts.filter((chart) => chart.grows !== "no");
    if (growing.length === 0) {
      if (!NO_GROWING_CHART[page.view]) failures.push(`${where(page)}: no chart grows, with its row or with the window.`);
      continue;
    }
    // A chart that grows with the window takes the height left, up to its largest height.
    const window_ = growing.filter((chart) => chart.grows === "window");
    const left = window.height - lowest(content);
    if (!pageIsTaller && window_.some((chart) => !atLargest(chart)) && left > LIMITS.empty * window.height) {
      failures.push(
        `${where(page)}: the screen ends ${Math.round(left)} pixels above the window's foot ` +
          `(${percent(left / window.height)} of its height) while a chart could still grow into that space.`,
      );
    }
  }
  expect(failures, failures.join("\n")).toEqual([]);
});

/** Checks the known gaps of one rule: each names an issue and a page the check visits. */
function checkGaps(rule: Gap["rule"], size: string, failures: string[]): Gap[] {
  const gaps = GAPS.filter((gap) => (gap.rule ?? "empty") === rule);
  for (const gap of gaps) {
    if (!Number.isInteger(gap.issue) || gap.issue <= 0) {
      failures.push(`known-gaps.json: ${where(gap)} at ${gap.size} names no issue that will fix it.`);
    }
    if (gap.size === size && !pages.some((page) => page.view === gap.view && page.choice === gap.choice)) {
      failures.push(`known-gaps.json: ${where(gap)} is not a page of the check; take it off the list.`);
    }
  }
  return gaps.filter((gap) => gap.size === size);
}

function report(info: TestInfo, title: string, known: string[]) {
  const size = info.project.name;
  if (known.length > 0) info.annotations.push({ type: title, description: known.join("\n") });
  console.log(known.length > 0 ? `${title} at ${size}:\n${known.join("\n")}` : `No ${title.toLowerCase()} at ${size}.`);
}

/** The part of a page the empty-area rule judges. The band below the content is left out
 * when each growing chart lines up with its row or is at its largest height: then that
 * band is the window being taller than the screen needs (requirement 7.22). */
function judged(measure: Measure): Box {
  const growing = measure.charts.filter((chart) => chart.grows !== "no");
  const done = growing.length > 0 && growing.every((chart) => chart.grows === "row" || atLargest(chart));
  if (!done) return measure.area;
  const end = Math.min(foot(measure.area), lowest(measure.content));
  return { ...measure.area, height: Math.max(0, end - measure.area.y) };
}

test("no screen leaves a large area empty", ({}, info) => {
  const size = info.project.name;
  const failures: string[] = [];
  const known: string[] = [];
  const gaps = checkGaps("empty", size, failures);
  for (const page of pages) {
    const empty = largestEmpty(usedSquares(judged(page.measure), page.measure.content));
    const gap = gaps.find((entry) => entry.view === page.view && entry.choice === page.choice);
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
  report(info, "Known gaps", known);
  expect(failures, failures.join("\n")).toEqual([]);
});

test("no text overlaps other text", ({}, info) => {
  const size = info.project.name;
  const failures: string[] = [];
  const known: string[] = [];
  const gaps = checkGaps("overlap", size, failures);
  for (const page of pages) {
    const { texts } = page.measure;
    const found = overlaps(texts.map((text) => text.box)).map(([a, b]) => `"${texts[a].text}" and "${texts[b].text}"`);
    const gap = gaps.find((entry) => entry.view === page.view && entry.choice === page.choice);
    if (found.length > 0) {
      const list = found.slice(0, 5).join("; ") + (found.length > 5 ? `; and ${found.length - 5} more` : "");
      if (gap) known.push(`${where(page)}: ${list}, a known overlap (#${gap.issue}).`);
      else failures.push(`${where(page)}: text overlaps other text: ${list}.`);
    } else if (gap) {
      failures.push(`${where(page)}: no text overlaps now; take it off known-gaps.json (#${gap.issue}).`);
    }
  }
  report(info, "Known overlaps", known);
  expect(failures, failures.join("\n")).toEqual([]);
});

/** How far text may run past its chart's edge before it counts as cut off, in pixels. */
const EDGE_PX = 1;

test("no text runs past the edge of its chart", ({}, info) => {
  const size = info.project.name;
  const failures: string[] = [];
  const known: string[] = [];
  const gaps = checkGaps("edge", size, failures);
  for (const page of pages) {
    const found = page.measure.texts
      .flatMap(({ text, whole, chart }) => (whole && chart ? [{ text, past: pastEdge(whole, chart) }] : []))
      .filter(({ past }) => past > EDGE_PX)
      .map(({ text, past }) => `"${text}" by ${Math.round(past)} px`);
    const gap = gaps.find((entry) => entry.view === page.view && entry.choice === page.choice);
    if (found.length > 0) {
      const list = found.slice(0, 5).join("; ") + (found.length > 5 ? `; and ${found.length - 5} more` : "");
      if (gap) known.push(`${where(page)}: ${list}, a known gap (#${gap.issue}).`);
      else failures.push(`${where(page)} at ${size}: text runs past the edge of its chart: ${list}.`);
    } else if (gap) {
      failures.push(`${where(page)}: no text runs past its chart now; take it off known-gaps.json (#${gap.issue}).`);
    }
  }
  report(info, "Known text past an edge", known);
  expect(failures, failures.join("\n")).toEqual([]);
});
