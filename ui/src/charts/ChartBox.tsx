// The space a chart is drawn in (docs/style-guide.md, "Filling the window"). The box
// measures its width and hands it to the chart, so the chart reaches across its space
// (requirement 7.20). A screen's main chart grows (requirement 7.21), in one of two ways:
//
// - "row": a chart that shares its row with another panel is as tall as that row. It is
//   placed over its box, so the box's height comes from the row and not from the chart;
//   what the chart draws besides its drawing (a legend, say) is measured and kept out of
//   the height handed over.
// - "window": a chart alone across the width takes a share of the window's spare height,
//   up to GROWTH_LIMIT times its smallest height. The share is worked out in script, from
//   the page's height without any growth, by one store for every such chart on the page.
//
// Never below the chart's smallest height. Where nothing can be measured, as in the tests,
// the chart gets the fallback size.

import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from "react";

import styles from "./ChartBox.module.css";

/** How far a chart alone across the width may grow: this many times its smallest height. */
export const GROWTH_LIMIT = 1.5;

export interface ChartSize {
  width: number;
  height: number;
}

export type Growth = "row" | "window";

export interface ChartBoxProps {
  /** The chart's smallest height, in pixels: the height of its drawing. */
  height: number;
  /** The width to draw at where nothing can be measured. */
  fallbackWidth: number;
  /** How a screen's main chart grows: with its row, or with the window up to a cap. */
  grow?: Growth;
  /** Draws the chart at the size given. */
  children: (size: ChartSize) => ReactNode;
}

/** The height a row chart is drawn at: what its box gives, less what the chart draws
 * besides its drawing, and never below its smallest height. */
export function drawnHeight(smallest: number, box: number | null, besides: number): number {
  if (box === null) return smallest;
  return Math.max(smallest, Math.floor(box - besides));
}

/** A chart growing with the window: its smallest and largest heights, and the growth it
 * is drawn with now. */
export interface WindowChart {
  smallest: number;
  largest: number;
  extra: number;
}

/**
 * Each window chart's growth. The page's height without any growth is the page's height
 * less every chart's growth now, so the answer does not change once it is given. The
 * window's spare height over that is shared equally, each share between nothing and what
 * takes the chart to its largest height.
 */
export function spareShares(charts: readonly WindowChart[], page: number, window: number): number[] {
  const grown = charts.reduce((sum, chart) => sum + chart.extra, 0);
  const spare = window - (page - grown);
  if (charts.length === 0 || spare <= 0) return charts.map(() => 0);
  const each = Math.floor(spare / charts.length);
  return charts.map((chart) => Math.max(0, Math.min(each, chart.largest - chart.smallest)));
}

/** The store of the page's window charts: it shares out the spare height whenever the
 * window or the page changes size. */
interface Grower extends WindowChart {
  give: (extra: number) => void;
}

const growers = new Set<Grower>();
let pageObserver: ResizeObserver | null = null;
let frame = 0;

function share() {
  frame = 0;
  const list = [...growers];
  const shares = spareShares(list, document.body.scrollHeight, window.innerHeight);
  list.forEach((grower, index) => grower.give(shares[index]));
}

function shareSoon() {
  if (frame === 0) frame = requestAnimationFrame(share);
}

function join(grower: Grower) {
  growers.add(grower);
  if (growers.size === 1) {
    if (typeof ResizeObserver === "undefined") return;
    pageObserver = new ResizeObserver(shareSoon);
    pageObserver.observe(document.body);
    window.addEventListener("resize", shareSoon);
  }
  shareSoon();
}

function leave(grower: Grower) {
  growers.delete(grower);
  if (growers.size === 0) {
    pageObserver?.disconnect();
    pageObserver = null;
    window.removeEventListener("resize", shareSoon);
  } else {
    shareSoon();
  }
}

/** The growth a window chart is given by the store; none when `active` is false. */
function useWindowShare(smallest: number, largest: number, active: boolean): number {
  const [extra, setExtra] = useState(0);
  const grower = useRef<Grower | null>(null);
  useEffect(() => {
    if (!active || typeof ResizeObserver === "undefined") return;
    const own: Grower = { smallest, largest, extra: 0, give: setExtra };
    grower.current = own;
    join(own);
    return () => {
      leave(own);
      grower.current = null;
    };
  }, [active, smallest, largest]);
  // The store works from the growth as drawn, so it is updated once the chart is drawn.
  useLayoutEffect(() => {
    if (grower.current) grower.current.extra = extra;
  }, [extra]);
  return active ? extra : 0;
}

export function ChartBox({ height, fallbackWidth, grow, children }: ChartBoxProps) {
  const box = useRef<HTMLDivElement | null>(null);
  const chart = useRef<HTMLDivElement | null>(null);
  const [width, setWidth] = useState(fallbackWidth);
  const [boxHeight, setBoxHeight] = useState<number | null>(null);
  const [besides, setBesides] = useState(0);
  const row = grow === "row";
  const largest = Math.round(height * GROWTH_LIMIT);
  const extra = useWindowShare(height, largest, grow === "window");

  const drawn = row ? drawnHeight(height, boxHeight, besides) : height + extra;

  useEffect(() => {
    const outer = box.current;
    const inner = chart.current;
    if (!outer || !inner || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width: w, height: h } = entry.contentRect;
        if (entry.target === outer) {
          if (w > 0) setWidth((was) => (Math.round(w) === was ? was : Math.round(w)));
          if (row && h > 0) setBoxHeight((was) => (Math.round(h) === was ? was : Math.round(h)));
        } else if (h > 0) {
          // The chart's whole height, less the height it was handed for its drawing.
          const handed = Number(inner.dataset.drawnHeight);
          const more = Math.max(0, Math.round(h - handed));
          setBesides((was) => (more === was ? was : more));
        }
      }
    });
    observer.observe(outer);
    if (row) observer.observe(inner);
    return () => observer.disconnect();
  }, [row]);

  return (
    <div
      ref={box}
      className={row ? `${styles.box} ${styles.row}` : styles.box}
      // A row box is never shorter than the chart at its smallest height.
      style={row ? { minHeight: height + besides } : undefined}
      data-chart-box=""
      data-chart-height={height}
      data-chart-grow={grow ?? "no"}
      data-chart-largest={grow === "window" ? largest : undefined}
    >
      <div ref={chart} className={row ? styles.over : undefined} data-drawn-height={drawn}>
        {children({ width, height: drawn })}
      </div>
    </div>
  );
}
