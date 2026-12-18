// The space a chart is drawn in (docs/style-guide.md, "Filling the window"). The box
// measures its width and hands it to the chart, so the chart reaches across its space
// (requirement 7.20). A screen's main chart is marked `grow`: its box takes the height its
// column gives it and the chart is drawn at that height, never below its smallest height
// (requirement 7.21). Where nothing can be measured, as in the tests, the chart gets the
// fallback size.
//
// A growing chart is placed over its box, so the box's height comes from the page's
// layout and not from the chart; otherwise each would wait for the other to grow. What the
// chart draws besides its drawing (a legend, say) is measured and kept out of the height
// handed over.

import { type ReactNode, useEffect, useRef, useState } from "react";

import styles from "./ChartBox.module.css";

export interface ChartSize {
  width: number;
  height: number;
}

export interface ChartBoxProps {
  /** The chart's smallest height, in pixels: the height of its drawing. */
  height: number;
  /** The width to draw at where nothing can be measured. */
  fallbackWidth: number;
  /** True for a screen's main chart, which takes the height left in the window. */
  grow?: boolean;
  /** Draws the chart at the size given. */
  children: (size: ChartSize) => ReactNode;
}

/** The height a growing chart is drawn at: what its box gives, less what the chart draws
 * besides its drawing, and never below its smallest height. */
export function drawnHeight(smallest: number, box: number | null, besides: number): number {
  if (box === null) return smallest;
  return Math.max(smallest, Math.floor(box - besides));
}

export function ChartBox({ height, fallbackWidth, grow = false, children }: ChartBoxProps) {
  const box = useRef<HTMLDivElement | null>(null);
  const chart = useRef<HTMLDivElement | null>(null);
  const [width, setWidth] = useState(fallbackWidth);
  const [boxHeight, setBoxHeight] = useState<number | null>(null);
  const [besides, setBesides] = useState(0);

  const drawn = grow ? drawnHeight(height, boxHeight, besides) : height;

  useEffect(() => {
    const outer = box.current;
    const inner = chart.current;
    if (!outer || !inner || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width: w, height: h } = entry.contentRect;
        if (entry.target === outer) {
          if (w > 0) setWidth((was) => (Math.round(w) === was ? was : Math.round(w)));
          if (grow && h > 0) setBoxHeight((was) => (Math.round(h) === was ? was : Math.round(h)));
        } else if (h > 0) {
          // The chart's whole height, less the height it was handed for its drawing.
          const handed = Number(inner.dataset.drawnHeight);
          const extra = Math.max(0, Math.round(h - handed));
          setBesides((was) => (extra === was ? was : extra));
        }
      }
    });
    observer.observe(outer);
    if (grow) observer.observe(inner);
    return () => observer.disconnect();
  }, [grow]);

  return (
    <div
      ref={box}
      className={grow ? `${styles.box} ${styles.grow}` : styles.box}
      // A growing box is never shorter than the chart at its smallest height.
      style={grow ? { minHeight: height + besides } : undefined}
      data-chart-box=""
      data-chart-height={height}
      data-chart-grow={grow ? "true" : "false"}
    >
      <div ref={chart} className={grow ? styles.over : undefined} data-drawn-height={drawn}>
        {children({ width, height: drawn })}
      </div>
    </div>
  );
}
