// Requirements 7.20 and 7.21: a chart box hands its chart the width of its space, and a
// growing chart the height its column gives it, never below the chart's smallest height.

import { act, cleanup, render } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ChartBox, type ChartSize, drawnHeight } from "./ChartBox";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

/** A stand-in for the browser's ResizeObserver: `report` sends an element's size. */
function stubObserver() {
  const observers: { callback: ResizeObserverCallback; targets: Element[] }[] = [];
  vi.stubGlobal(
    "ResizeObserver",
    class {
      targets: Element[] = [];
      constructor(callback: ResizeObserverCallback) {
        observers.push({ callback, targets: this.targets });
      }
      observe(target: Element) {
        this.targets.push(target);
      }
      disconnect() {
        this.targets.length = 0;
      }
    },
  );
  return (target: Element, width: number, height: number) =>
    act(() => {
      for (const { callback, targets } of observers) {
        if (targets.includes(target)) {
          callback([{ target, contentRect: { width, height } } as ResizeObserverEntry], {} as ResizeObserver);
        }
      }
    });
}

/** Draws a chart box whose chart records each size it is handed. */
function drawBox(props: { height: number; fallbackWidth: number; grow?: boolean }) {
  const sizes: ChartSize[] = [];
  const { container } = render(
    <ChartBox {...props}>
      {(size) => {
        sizes.push(size);
        return <svg width={size.width} height={size.height} />;
      }}
    </ChartBox>,
  );
  const box = container.querySelector("[data-chart-box]") as HTMLElement;
  const chart = box.firstElementChild as HTMLElement;
  return { box, chart, last: () => sizes[sizes.length - 1] };
}

test("hands its chart the fallback size where nothing is measured", () => {
  const { box, last } = drawBox({ height: 260, fallbackWidth: 760, grow: true });

  expect(last()).toEqual({ width: 760, height: 260 });
  expect(box.dataset.chartHeight).toBe("260");
  expect(box.dataset.chartGrow).toBe("true");
});

test("hands its chart the width of its space", () => {
  const report = stubObserver();
  const { box, last } = drawBox({ height: 230, fallbackWidth: 560 });

  report(box, 1006, 230);

  expect(last()).toEqual({ width: 1006, height: 230 });
  expect(box.dataset.chartGrow).toBe("false");
});

test("a box that does not grow keeps its chart at its smallest height", () => {
  const report = stubObserver();
  const { box, last } = drawBox({ height: 230, fallbackWidth: 560 });

  report(box, 1006, 900);

  expect(last().height).toBe(230);
});

test("a growing chart takes its box's height, less what it draws besides its drawing", () => {
  const report = stubObserver();
  const { box, chart, last } = drawBox({ height: 300, fallbackWidth: 1180, grow: true });

  // The chart with its legend is 336 tall when handed 300: 36 besides its drawing.
  report(chart, 1180, 336);
  expect(box.style.minHeight).toBe("336px");

  report(box, 1200, 700);
  expect(last()).toEqual({ width: 1200, height: 664 });
});

test("a growing chart is never handed a height below its smallest", () => {
  const report = stubObserver();
  const { box, last } = drawBox({ height: 300, fallbackWidth: 1180, grow: true });

  report(box, 1200, 120);

  expect(last()).toEqual({ width: 1200, height: 300 });
});

test("the drawn height: the box less what is drawn besides, never below the smallest", () => {
  expect(drawnHeight(300, null, 0)).toBe(300);
  expect(drawnHeight(300, 700, 36)).toBe(664);
  expect(drawnHeight(300, 320, 36)).toBe(300);
  expect(drawnHeight(260, 400.6, 0)).toBe(400);
});
