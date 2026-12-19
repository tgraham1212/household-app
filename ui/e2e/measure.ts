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
  /** How its box grows (requirement 7.21): with its row, with the window up to its
   * largest height, or not at all. */
  grows: "row" | "window" | "no";
  /** Its smallest height, given by its box. */
  smallest: number | null;
  /** Its largest height, given by a box that grows with the window. */
  largest: number | null;
}

/** A piece of text that is shown, and its box (requirement 7.23). */
export interface Text {
  box: Box;
  /** Its first 30 characters, to name it in a message. */
  text: string;
  /** For text in a chart: its box before anything cuts it, and the box of the outermost
   * drawing it sits in (requirement 7.24). A drawing cuts what runs past its edge. */
  whole?: Box;
  chart?: Box;
}

export interface Measure {
  window: { width: number; height: number };
  /** The part of the page judged: from under the header to the foot of the window or the
   * page, whichever is lower. */
  area: Box;
  /** Everything that counts as content: lines of text, charts, images, fields, buttons, rules. */
  content: Box[];
  charts: Chart[];
  /** Every piece of text that is shown, chart labels included, cut to what can be seen. */
  texts: Text[];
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

      // Every piece of text that is shown (7.23), chart labels included. Text that is hidden,
      // kept for screen readers only, or scrolled or cut out of its box is left out or cut to
      // what shows.
      type Found = { x: number; y: number; width: number; height: number };
      const texts: { box: Found; text: string; whole?: Found; chart?: Found }[] = [];
      const outermost = (element: Element): SVGSVGElement | null => {
        let found: SVGSVGElement | null = null;
        for (let at = element.closest("svg"); at; at = at.parentElement?.closest("svg") ?? null) found = at;
        return found;
      };
      const clips = new Map<Element, DOMRect | null>();
      const clipOf = (element: Element): DOMRect | null => {
        if (clips.has(element)) return clips.get(element) ?? null;
        const style = getComputedStyle(element);
        const own = style.overflowX !== "visible" || style.overflowY !== "visible" ? element.getBoundingClientRect() : null;
        const outer = element.parentElement ? clipOf(element.parentElement) : null;
        let clip = own ?? outer;
        if (own && outer) {
          const x = Math.max(own.left, outer.left);
          const y = Math.max(own.top, outer.top);
          clip = new DOMRect(x, y, Math.max(0, Math.min(own.right, outer.right) - x), Math.max(0, Math.min(own.bottom, outer.bottom) - y));
        }
        clips.set(element, clip);
        return clip;
      };
      const shown = (element: Element) =>
        element.checkVisibility({ opacityProperty: true, visibilityProperty: true }) &&
        !element.closest("title, desc, style, script, .recharts-tooltip-wrapper");
      const measured = new Set<Element>();
      const textWalker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let node = textWalker.nextNode(); node; node = textWalker.nextNode()) {
        const words = node.textContent?.trim();
        const parent = node.parentElement;
        if (!words || !parent || !shown(parent)) continue;
        // Each line the text takes. React may write one chart label as several pieces of text
        // in one element ("name", " ", "value"), so each piece is measured on its own; where
        // the browser gives no box for a piece in a chart, the element's box stands in, once.
        const range = document.createRange();
        range.selectNodeContents(node);
        let rects = [...range.getClientRects()].filter((rect) => rect.width > 0 && rect.height > 0);
        if (rects.length === 0 && parent.closest("svg")) {
          if (measured.has(parent)) continue;
          measured.add(parent);
          rects = [parent.getBoundingClientRect()];
        }
        const clip = clipOf(parent);
        const drawing = outermost(parent);
        for (const rect of rects) {
          let { left, top, right, bottom } = rect;
          if (clip) {
            left = Math.max(left, clip.left);
            top = Math.max(top, clip.top);
            right = Math.min(right, clip.right);
            bottom = Math.min(bottom, clip.bottom);
          }
          // Text cut to under 2 pixels is not shown (text for screen readers only is cut to 1).
          if (right - left < 2 || bottom - top < 2) continue;
          texts.push({
            box: { x: left, y: top, width: right - left, height: bottom - top },
            text: words.slice(0, 30),
            ...(drawing ? { whole: box(rect), chart: box(drawing.getBoundingClientRect()) } : {}),
          });
        }
      }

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
          const largest = space?.dataset.chartLargest;
          const kind = space?.dataset.chartGrow;
          return {
            name,
            chart: box(rect),
            space: space ? box(space.getBoundingClientRect()) : null,
            grows: (kind === "row" || kind === "window" ? kind : "no") as "row" | "window" | "no",
            smallest: given ? Number(given) : null,
            largest: largest ? Number(largest) : null,
          };
        });

      return {
        window: { width, height: window.innerHeight },
        area: { x: 0, y: top, width, height: foot - top },
        content,
        charts,
        texts,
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

/** The views-row choices the check covers (requirement 7.22): the period. Other filters, such as
 * a choice of accounts, are not covered; the searches are, below (CHECKED_NARROWING). */
export const CHECKED_CHOICES = ["Period"];

/** Drop-down choices the check also covers, by view: By category with Income chosen has a
 * layout of its own (requirements 7.22 and 11.19). The label is the drop-down's own. */
export const CHECKED_DROP_DOWNS: Record<string, { label: string; option: string }[]> = {
  "cash-flow/by-category": [{ label: "Group or category", option: "Income" }],
};

/** A search and a heading menu's choice the check also covers, by view (requirements 11.40 to
 * 11.43 and 12.55 to 12.58). The menu is closed before measuring: open, it sits over the rows
 * on purpose. */
export const CHECKED_NARROWING: Record<string, { search: string; heading: string; role: "checkbox" | "radio"; option: string }> = {
  "cash-flow/register": { search: "market", heading: "Category", role: "checkbox", option: "Food" },
  "investments/trades": { search: "brokerage", heading: "Gain", role: "radio", option: "Losses" },
};

/** Types the view's covered search and makes its heading menu's choice; false when the view has none. */
export async function narrow(page: Page, view: string): Promise<boolean> {
  const state = CHECKED_NARROWING[view];
  if (!state) return false;
  await page.getByRole("searchbox").first().fill(state.search);
  await page.keyboard.press("Enter");
  await settle(page);
  await page.getByRole("button", { name: new RegExp(`^${state.heading}($|,)`) }).click();
  const menu = page.getByRole("dialog", { name: state.heading });
  await menu.getByRole(state.role, { name: state.option, exact: true }).click();
  if (await menu.isVisible()) await page.keyboard.press("Escape");
  await settle(page);
  return true;
}

/** The other options of the covered choices, as (group, option) pairs. The option shown
 * first is the view's own, measured as the view opens. */
export async function choices(page: Page, view: string): Promise<{ group: string; option: string }[]> {
  const dropDowns = (CHECKED_DROP_DOWNS[view] ?? []).map(({ label, option }) => ({ group: label, option }));
  const buttons = await page.evaluate(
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
  return [...buttons, ...dropDowns];
}

/** Picks one option of a views-row group, or of a covered drop-down. */
export async function choose(page: Page, group: string, option: string): Promise<void> {
  if (Object.values(CHECKED_DROP_DOWNS).some((list) => list.some((choice) => choice.label === group))) {
    await page.locator("header").getByLabel(group).selectOption({ label: option });
    await settle(page);
    return;
  }
  await page
    .locator(`header [role=group][aria-label="${group}"] button`, { hasText: option })
    .first()
    .click();
  await settle(page);
}
