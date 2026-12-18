// What the screen-fill check reads from a page (design Decision 3 of the screen-fill-check
// change): where its content is, and each chart with the space it was given. The rules
// themselves are judged in screen-fill.spec.ts with fill-math.ts.

import type { Page } from "@playwright/test";
import { VIEWS } from "../src/menu";
import type { Box } from "./fill-math";

/** A chart: an outermost drawing at least this large. Smaller ones (a figure's sparkline,
 * an icon) are marks, not charts. */
export const CHART_SMALLEST = { width: 120, height: 60 };

export interface Chart {
  /** The heading of the panel it sits in, or its own title. */
  name: string;
  chart: Box;
  /** The chart box it sits in (`data-chart-box`), or null when it has none. */
  space: Box | null;
  /** Whether its box grows with the window (requirement 7.21). */
  grows: boolean;
  /** Its smallest height, given by its box. */
  smallest: number | null;
}

export interface Measure {
  window: { width: number; height: number };
  /** The part of the page judged: from under the header to the foot of the window or the
   * page, whichever is lower. */
  area: Box;
  /** Everything that counts as content: lines of text, charts, images, fields, buttons, rules. */
  content: Box[];
  charts: Chart[];
}

/** Reads the page as it is drawn now, scrolled to the top. Runs inside the page. */
export async function measure(page: Page): Promise<Measure> {
  return page.evaluate(
    ({ smallest }) => {
      window.scrollTo(0, 0);
      const box = (rect: DOMRect) => ({ x: rect.left, y: rect.top, width: rect.width, height: rect.height });
      const header = document.querySelector("header");
      const top = header ? Math.ceil(header.getBoundingClientRect().bottom) : 0;
      const width = window.innerWidth;
      const foot = Math.max(window.innerHeight, document.documentElement.scrollHeight);
      const content: { x: number; y: number; width: number; height: number }[] = [];

      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (!node.textContent?.trim() || node.parentElement?.closest("svg")) continue;
        const range = document.createRange();
        range.selectNodeContents(node);
        for (const rect of range.getClientRects()) content.push(box(rect));
      }
      const drawings = [...document.querySelectorAll("svg")].filter((svg) => !svg.parentElement?.closest("svg"));
      const marks = document.querySelectorAll("img, input, select, button, canvas, hr, [role=img]");
      for (const element of [...drawings, ...marks]) content.push(box(element.getBoundingClientRect()));

      const charts = drawings
        .map((svg) => ({ svg, rect: svg.getBoundingClientRect() }))
        .filter(({ rect }) => rect.width >= smallest.width && rect.height >= smallest.height)
        .map(({ svg, rect }) => {
          const space = svg.closest<HTMLElement>("[data-chart-box]");
          const panel = svg.closest("section");
          const name =
            panel?.querySelector("h2, h3")?.textContent?.trim() ||
            svg.getAttribute("aria-label") ||
            svg.querySelector("title")?.textContent?.trim() ||
            "a chart";
          const given = space?.dataset.chartHeight;
          return {
            name,
            chart: box(rect),
            space: space ? box(space.getBoundingClientRect()) : null,
            grows: space?.dataset.chartGrow === "true",
            smallest: given ? Number(given) : null,
          };
        });

      return {
        window: { width, height: window.innerHeight },
        area: { x: 0, y: top, width, height: foot - top },
        content,
        charts,
      };
    },
    { smallest: CHART_SMALLEST },
  );
}

/** The views of the five tabs, from the screen's own menu (Settings is not checked). */
export const CHECKED_VIEWS = VIEWS.filter((view) => view.built && view.section !== "settings").map(
  ({ section, view }) => `${section}/${view}`,
);

/** How long the page must go without a change before it is measured, and the longest wait. */
const QUIET_MS = 600;
const LONGEST_MS = 20_000;

/** Waits until the engine's answers are in, the fonts are loaded and the page has stopped
 * changing: a chart drawn after its answer arrives, or after its box is measured, is in
 * place before anything is measured. */
export async function settle(page: Page): Promise<void> {
  await page.waitForLoadState("networkidle");
  await page.evaluate(
    async ({ quiet, longest }) => {
      await document.fonts.ready;
      await new Promise<void>((done) => {
        const finish = () => {
          observer.disconnect();
          clearTimeout(timer);
          clearTimeout(limit);
          done();
        };
        let timer = setTimeout(finish, quiet);
        const limit = setTimeout(finish, longest);
        const observer = new MutationObserver(() => {
          clearTimeout(timer);
          timer = setTimeout(finish, quiet);
        });
        observer.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
      });
      await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    },
    { quiet: QUIET_MS, longest: LONGEST_MS },
  );
}

/** Opens a view through the header, as the owner would: its tab, then the view. */
export async function open(page: Page, place: string): Promise<void> {
  const [section] = place.split("/");
  await page.locator(`header a[href="#${section}"]`).first().click();
  await settle(page);
  const view = page.locator(`header a[href="#${place}"]`);
  if ((await view.count()) > 0) await view.first().click();
  await settle(page);
  // A tab with one view (the Overview) has no view link; its tab is marked instead.
  const current = `header a[aria-current="page"][href="#${place}"], header a[aria-current="page"][href="#${section}"]`;
  if ((await page.locator(current).count()) === 0) {
    throw new Error(`Could not open ${place}.`);
  }
}

/** The views-row choices the check covers (requirement 7.22): the period, and the Table and
 * Charts switch. Filters, such as the register's or a choice of accounts, are not covered. */
export const CHECKED_CHOICES = ["Period", "Show as"];

/** The other options of the covered choices, as (group, option) pairs. The option shown
 * first is the view's own, measured as the view opens. */
export async function choices(page: Page): Promise<{ group: string; option: string }[]> {
  return page.evaluate(
    (checked) =>
      [...document.querySelectorAll("header [role=group]")]
        .filter((group) => checked.includes(group.getAttribute("aria-label") ?? ""))
        .flatMap((group) =>
          [...group.querySelectorAll("button")]
            .filter((button) => button.getAttribute("aria-pressed") !== "true")
            .map((button) => ({ group: group.getAttribute("aria-label") ?? "", option: button.textContent?.trim() ?? "" })),
        ),
    CHECKED_CHOICES,
  );
}

/** Picks one option of a views-row group. */
export async function choose(page: Page, group: string, option: string): Promise<void> {
  await page
    .locator(`header [role=group][aria-label="${group}"] button`, { hasText: option })
    .first()
    .click();
  await settle(page);
}
