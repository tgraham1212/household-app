// Requirements 7.20 and 7.21: a chart box hands its chart the width of its space; a chart
// that grows with its row the height its row gives it; and a chart that grows with the
// window a share of the window's spare height, up to its largest height. Never below the
// chart's smallest height.

import { act, cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it, test, vi } from "vitest";

import { ChartBox, type ChartSize, drawnHeight, GROWTH_LIMIT, spareShares } from "./ChartBox";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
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
function drawBox(props: { height: number; fallbackWidth: number; grow?: "row" | "window" }) {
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
  const { box, last } = drawBox({ height: 260, fallbackWidth: 760, grow: "row" });

  expect(last()).toEqual({ width: 760, height: 260 });
  expect(box.dataset.chartHeight).toBe("260");
  expect(box.dataset.chartGrow).toBe("row");
});

test("hands its chart the width of its space", () => {
  const report = stubObserver();
  const { box, last } = drawBox({ height: 230, fallbackWidth: 560 });

  report(box, 1006, 230);

  expect(last()).toEqual({ width: 1006, height: 230 });
  expect(box.dataset.chartGrow).toBe("no");
});

test("a box that does not grow keeps its chart at its smallest height", () => {
  const report = stubObserver();
  const { box, last } = drawBox({ height: 230, fallbackWidth: 560 });

  report(box, 1006, 900);

  expect(last().height).toBe(230);
});

test("a row chart takes its box's height, less what it draws besides its drawing", () => {
  const report = stubObserver();
  const { box, chart, last } = drawBox({ height: 300, fallbackWidth: 1180, grow: "row" });

  // The chart with its legend is 336 tall when handed 300: 36 besides its drawing.
  report(chart, 1180, 336);
  expect(box.style.minHeight).toBe("336px");

  report(box, 1200, 700);
  expect(last()).toEqual({ width: 1200, height: 664 });
});

test("a row chart is never handed a height below its smallest", () => {
  const report = stubObserver();
  const { box, last } = drawBox({ height: 300, fallbackWidth: 1180, grow: "row" });

  report(box, 1200, 120);

  expect(last()).toEqual({ width: 1200, height: 300 });
});

test("the drawn height: the box less what is drawn besides, never below the smallest", () => {
  expect(drawnHeight(300, null, 0)).toBe(300);
  expect(drawnHeight(300, 700, 36)).toBe(664);
  expect(drawnHeight(300, 320, 36)).toBe(300);
  expect(drawnHeight(260, 400.6, 0)).toBe(400);
});

test("a window chart may grow to 1.5 times its smallest height", () => {
  expect(GROWTH_LIMIT).toBe(1.5);
  const { box } = drawBox({ height: 300, fallbackWidth: 1180, grow: "window" });
  expect(box.dataset.chartGrow).toBe("window");
  expect(box.dataset.chartLargest).toBe("450");
});

describe("the window's spare height", () => {
  const chart = (smallest: number, extra = 0) => ({ smallest, largest: smallest * 1.5, extra });

  it("goes to a window chart, up to its largest height", () => {
    // A page 900 tall in a window 1,350 tall: 450 spare; the chart may take 150.
    expect(spareShares([chart(300)], 900, 1350)).toEqual([150]);
    expect(spareShares([chart(300)], 1300, 1350)).toEqual([50]);
  });

  it("is worked out from the page without growth, so the answer does not change once given", () => {
    // The same page with the chart already grown by 50 gives 50 again.
    expect(spareShares([chart(300, 50)], 1350, 1350)).toEqual([50]);
  });

  it("is shared equally between window charts", () => {
    expect(spareShares([chart(220), chart(220)], 1250, 1350)).toEqual([50, 50]);
  });

  it("is none on a page already taller than the window", () => {
    expect(spareShares([chart(300), chart(220)], 1600, 1350)).toEqual([0, 0]);
  });
});

test("a window chart is drawn at its smallest height where nothing can be measured", () => {
  const { last } = drawBox({ height: 280, fallbackWidth: 1180, grow: "window" });

  expect(last()).toEqual({ width: 1180, height: 280 });
});

test("a window chart takes the window's spare height", () => {
  stubObserver();
  vi.stubGlobal("requestAnimationFrame", (run: FrameRequestCallback) => {
    run(0);
    return 1;
  });
  vi.spyOn(document.body, "scrollHeight", "get").mockReturnValue(1000);
  vi.stubGlobal("innerHeight", 1100);

  const { last } = drawBox({ height: 280, fallbackWidth: 1180, grow: "window" });

  // 100 spare, under the 140 it may take.
  expect(last().height).toBe(380);
});
